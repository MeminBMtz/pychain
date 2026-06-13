from __future__ import annotations
from typing import List, Optional
from core.block import Block
from core.transaction import Transaction
from core.utxo_set import UTXOSet
from core.crypto_utils import sha256_hash
from core.difficulty_adjuster import DifficultyAdjuster

class Blockchain:
    """
    Administra la cadena de bloques completa.

    Responsabilidades:
    - Mantener la lista ordenada de bloques
    - Mantener el UTXOSet actualizado con cada bloque confirmado
    - Validar la integridad completa de la cadena
    - Proveer consultas: balance, historial, bloques por dirección
    """

    MINING_REWARD = 50.0
    DIFFICULTY = 3          # 3 ceros iniciales — rápido para pruebas

    def __init__(self):
        self.chain: List[Block] = []
        self.utxo_set: UTXOSet = UTXOSet()
        self.difficulty: int = self.DIFFICULTY
        self.mining_reward: float = self.MINING_REWARD

    @classmethod
    def create(cls, miner_wallet) -> Blockchain:
        """
        Inicializa la blockchain con el bloque génesis.
        El minero recibe la recompensa inicial del génesis.
        """
        bc = cls()
        genesis = Block.create_genesis(
            miner_address=miner_wallet.address,
            reward=cls.MINING_REWARD,
        )
        bc._apply_and_append(genesis)
        return bc

    def add_block(self, block: Block) -> None:
        self._validate_new_block(block)
        self._apply_and_append(block)
        adjusted = DifficultyAdjuster.apply_if_needed(self)
        if adjusted:
            self._last_difficulty_adjustment = {
                "block": block.header.index,
                "new_difficulty": adjusted,
            }

    def _apply_and_append(self, block: Block) -> None:
        """Aplica las transacciones al UTXOSet y añade el bloque a la cadena."""
        self.utxo_set.apply_block_transactions(block.transactions)
        self.chain.append(block)

    def _validate_new_block(self, block: Block) -> None:
        """
        Valida un bloque candidato antes de añadirlo.
        Lanza ValueError si algo es inválido.
        """
        last_block = self.last_block

        if block.header.index != last_block.header.index + 1:
            raise ValueError(
                f"Índice inválido: esperado {last_block.header.index + 1}, "
                f"recibido {block.header.index}"
            )

        if block.header.previous_hash != last_block.hash:
            raise ValueError(
                f"previous_hash no encadena con el último bloque"
            )

        recalculated = block.calculate_hash()
        if recalculated != block.hash:
            raise ValueError("El hash del bloque no coincide con su contenido")

        if not block.is_valid_proof():
            raise ValueError(
                f"El bloque no cumple la dificultad requerida ({self.difficulty})"
            )

    def is_chain_valid(self) -> bool:
        """
        Revalida la cadena completa desde el bloque génesis.
        Detecta cualquier alteración en bloques históricos.
        """
        for i in range(1, len(self.chain)):
            current = self.chain[i]
            previous = self.chain[i - 1]

            if current.hash != current.calculate_hash():
                return False

            if current.header.previous_hash != previous.hash:
                return False

            if not current.is_valid_proof():
                return False

        return True

    def get_balance(self, address: str) -> float:
        """Balance derivado del UTXOSet — nunca almacenado directamente."""
        return self.utxo_set.get_balance(address)

    def get_transactions_for_address(self, address: str) -> List[dict]:
        """
        Retorna el historial de transacciones de una dirección.
        Recorre todos los bloques buscando txs donde participa la dirección.
        """
        history = []
        for block in self.chain:
            for tx in block.transactions:
                involved = (
                    tx.sender_address == address
                    or any(o.address == address for o in tx.outputs)
                )
                if involved:
                    history.append({
                        "block_index": block.header.index,
                        "tx_id": tx.tx_id,
                        "sender": tx.sender_address,
                        "outputs": [o.to_dict() for o in tx.outputs],
                        "fee": tx.fee,
                        "is_coinbase": tx.is_coinbase,
                    })
        return history

    @property
    def last_block(self) -> Block:
        return self.chain[-1]

    @property
    def height(self) -> int:
        return len(self.chain)

    def to_dict(self) -> dict:
        return {
            "difficulty": self.difficulty,
            "mining_reward": self.mining_reward,
            "chain": [block.to_dict() for block in self.chain],
        }

    @classmethod
    def from_dict(cls, data: dict, utxo_set: UTXOSet) -> Blockchain:
        """
        Reconstruye la blockchain desde JSON persistido.
        El UTXOSet se pasa externamente (ya reconstruido desde su propio JSON).
        """
        bc = cls()
        bc.difficulty = data["difficulty"]
        bc.mining_reward = data["mining_reward"]
        bc.chain = [Block.from_dict(b) for b in data["chain"]]
        bc.utxo_set = utxo_set
        return bc

    def __repr__(self) -> str:
        return (
            f"Blockchain(height={self.height}, "
            f"difficulty={self.difficulty}, "
            f"utxos={len(self.utxo_set)})"
        )