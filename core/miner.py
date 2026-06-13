from __future__ import annotations
from typing import List
from core.block import Block
from core.transaction import Transaction
from core.blockchain import Blockchain


class Miner:
    """
    Ejecuta el Proof of Work para minar nuevos bloques.

    Responsabilidades:
    - Recolectar fees de las transacciones pendientes
    - Crear la transacción coinbase (recompensa + fees)
    - Ejecutar el loop de PoW incrementando el nonce
    - Retornar el bloque minado listo para añadir a la cadena
    """

    def __init__(self, wallet):
        self.wallet = wallet
        self.blocks_mined: int = 0

    def mine_block(
        self,
        blockchain: Blockchain,
        pending_transactions: List[Transaction],
    ) -> Block:
        """
        Mina un nuevo bloque con las transacciones pendientes.

        Proceso:
        1. Calcula el total de fees de las txs pendientes
        2. Crea coinbase: reward + fees (incentivo del minero)
        3. Construye el bloque con [coinbase] + pending_txs
        4. Ejecuta PoW: incrementa nonce hasta cumplir dificultad
        5. Retorna bloque con hash válido
        """
        total_fees = self._collect_fees(pending_transactions)
        reward = blockchain.mining_reward + total_fees

        coinbase = Transaction.create_coinbase(
            miner_address=self.wallet.address,
            reward=reward,
            block_height=blockchain.height,
        )

        all_transactions = [coinbase] + pending_transactions

        block = Block.create(
            index=blockchain.height,
            transactions=all_transactions,
            previous_hash=blockchain.last_block.hash,
            difficulty=blockchain.difficulty,
        )

        block = self._proof_of_work(block)
        self.blocks_mined += 1

        return block

    def _proof_of_work(self, block: Block) -> Block:
        """
        Loop de Proof of Work.
        Incrementa el nonce hasta que el hash del bloque
        comience con `difficulty` ceros consecutivos.
        """
        target = "0" * block.header.difficulty

        while not block.hash.startswith(target):
            block.header.nonce += 1
            block.hash = block.calculate_hash()

        return block

    def _collect_fees(self, transactions: List[Transaction]) -> float:
        """Suma los fees de todas las transacciones no-coinbase."""
        return sum(tx.fee for tx in transactions if not tx.is_coinbase)

    def __repr__(self) -> str:
        return (
            f"Miner(address={self.wallet.address[:12]}..., "
            f"blocks_mined={self.blocks_mined})"
        )