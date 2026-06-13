from __future__ import annotations
import json
import time
from dataclasses import dataclass, field
from typing import List
from core.crypto_utils import sha256_hash, double_sha256
from core.transaction import Transaction


@dataclass
class BlockHeader:
    """
    Contiene los metadatos criptográficos del bloque.
    El hash del bloque se calcula exclusivamente desde este header.
    """
    index: int
    timestamp: float
    previous_hash: str
    merkle_root: str
    nonce: int = 0
    difficulty: int = 4         # cantidad de ceros iniciales requeridos

    def to_dict(self) -> dict:
        return {
            "index": self.index,
            "timestamp": self.timestamp,
            "previous_hash": self.previous_hash,
            "merkle_root": self.merkle_root,
            "nonce": self.nonce,
            "difficulty": self.difficulty,
        }

    @classmethod
    def from_dict(cls, data: dict) -> BlockHeader:
        return cls(**data)


@dataclass
class Block:
    """
    Unidad fundamental de la blockchain.
    Encadena transacciones mediante hashes criptográficos.
    """
    header: BlockHeader
    transactions: List[Transaction]
    hash: str = ""              # calculado después de minar

    @classmethod
    def create(
        cls,
        index: int,
        transactions: List[Transaction],
        previous_hash: str,
        difficulty: int = 4,
    ) -> Block:
        """
        Factory method: construye un bloque listo para ser minado.
        El hash estará vacío hasta que el minero encuentre el nonce correcto.
        """
        merkle_root = cls._compute_merkle_root(transactions)
        header = BlockHeader(
            index=index,
            timestamp=time.time(),
            previous_hash=previous_hash,
            merkle_root=merkle_root,
            nonce=0,
            difficulty=difficulty,
        )
        block = cls(header=header, transactions=transactions, hash="")
        block.hash = block.calculate_hash()
        return block

    @classmethod
    def create_genesis(cls, miner_address: str, reward: float = 50.0) -> Block:
        """
        Crea el bloque génesis: el primero de la cadena.
        Su previous_hash es una cadena de ceros por convención.
        Contiene una coinbase que premia al creador.
        """
        coinbase = Transaction.create_coinbase(
            miner_address=miner_address,
            reward=reward,
            block_height=0,
        )
        header = BlockHeader(
            index=0,
            timestamp=time.time(),
            previous_hash="0" * 64,
            merkle_root=cls._compute_merkle_root([coinbase]),
            nonce=0,
            difficulty=1,       # génesis tiene dificultad mínima
        )
        block = cls(header=header, transactions=[coinbase], hash="")
        block.hash = block.calculate_hash()
        return block

    def calculate_hash(self) -> str:
        """
        Calcula el hash del bloque a partir de su header.
        Usar double_sha256 igual que Bitcoin para mayor seguridad.
        """
        header_str = json.dumps(self.header.to_dict(), sort_keys=True)
        return double_sha256(header_str)

    def is_valid_proof(self) -> bool:
        """
        Verifica que el hash cumple la dificultad requerida.
        Un hash válido comienza con `difficulty` ceros.
        Ejemplo con difficulty=4: hash debe empezar con "0000..."
        """
        target = "0" * self.header.difficulty
        return self.hash.startswith(target)

    def get_transaction_ids(self) -> List[str]:
        return [tx.tx_id for tx in self.transactions]

    @staticmethod
    def _compute_merkle_root(transactions: List[Transaction]) -> str:
        """
        Calcula el Merkle root de las transacciones.

        Proceso simplificado (árbol binario de hashes):
        1. Parte de los tx_ids de cada transacción
        2. Hashea pares adyacentes hasta quedar con un solo hash
        3. Si hay número impar, duplica el último elemento

        Esto garantiza que cualquier cambio en cualquier tx
        modifica el merkle_root y por ende invalida el bloque.
        """
        if not transactions:
            return sha256_hash("empty_block")

        hashes = [sha256_hash(tx.tx_id) for tx in transactions]

        while len(hashes) > 1:
            if len(hashes) % 2 != 0:
                hashes.append(hashes[-1])  # duplica el último si es impar

            next_level = []
            for i in range(0, len(hashes), 2):
                combined = hashes[i] + hashes[i + 1]
                next_level.append(sha256_hash(combined))
            hashes = next_level

        return hashes[0]

    def to_dict(self) -> dict:
        return {
            "header": self.header.to_dict(),
            "transactions": [tx.to_dict() for tx in self.transactions],
            "hash": self.hash,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Block:
        return cls(
            header=BlockHeader.from_dict(data["header"]),
            transactions=[Transaction.from_dict(tx) for tx in data["transactions"]],
            hash=data["hash"],
        )

    def __repr__(self) -> str:
        return (
            f"Block(index={self.header.index}, "
            f"txs={len(self.transactions)}, "
            f"hash={self.hash[:12]}..., "
            f"nonce={self.header.nonce})"
        )