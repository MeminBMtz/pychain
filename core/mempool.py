from __future__ import annotations
from typing import Dict, List, Literal
from core.transaction import Transaction
from core.utxo_set import UTXOSet
from core.validator import TransactionValidator, ValidationResult
from core.block import Block


class Mempool:
    """
    Pool de transacciones pendientes de confirmación.

    Responsabilidades:
    - Validar transacciones antes de aceptarlas
    - Priorizar por fee para maximizar ingresos del minero
    - Limpiar transacciones ya confirmadas en un bloque
    - Persistir su estado entre sesiones
    """

    def __init__(self):
        self._transactions: Dict[str, Transaction] = {}
        self._arrival_order: List[str] = []   # para estrategia FIFO

    def add_transaction(
        self,
        tx: Transaction,
        utxo_set: UTXOSet,
    ) -> ValidationResult:
        """
        Intenta agregar una transacción a la mempool.
        La valida completamente antes de aceptarla.
        Retorna ValidationResult para que la UI muestre el motivo del rechazo.
        """
        if tx.tx_id in self._transactions:
            result = ValidationResult(is_valid=False)
            result.add_error(f"Transacción {tx.tx_id[:12]}... ya está en la mempool")
            return result

        result = TransactionValidator.validate(tx, utxo_set)
        if result.is_valid:
            self._transactions[tx.tx_id] = tx
            self._arrival_order.append(tx.tx_id)

        return result

    def get_transactions(
        self,
        max_count: int = 10,
        strategy: Literal["fee", "fifo"] = "fee",
    ) -> List[Transaction]:
        """
        Retorna transacciones para incluir en el próximo bloque.

        Estrategias:
            "fee"  — mayor fee primero (maximiza ingresos del minero)
            "fifo" — orden de llegada (más justo para usuarios)
        """
        txs = list(self._transactions.values())

        if strategy == "fee":
            txs.sort(key=lambda tx: tx.fee, reverse=True)
        elif strategy == "fifo":
            txs.sort(key=lambda tx: self._arrival_order.index(tx.tx_id))

        return txs[:max_count]

    def remove_confirmed(self, block: Block) -> None:
        """
        Elimina de la mempool las transacciones que fueron confirmadas en un bloque.
        Se llama después de que un bloque se añade a la cadena.
        """
        for tx in block.transactions:
            if tx.tx_id in self._transactions:
                del self._transactions[tx.tx_id]
            if tx.tx_id in self._arrival_order:
                self._arrival_order.remove(tx.tx_id)

    def remove_transaction(self, tx_id: str) -> bool:
        """Elimina una transacción específica de la mempool."""
        if tx_id in self._transactions:
            del self._transactions[tx_id]
            if tx_id in self._arrival_order:
                self._arrival_order.remove(tx_id)
            return True
        return False

    def has_transaction(self, tx_id: str) -> bool:
        return tx_id in self._transactions

    def size(self) -> int:
        return len(self._transactions)

    def total_fees(self) -> float:
        return sum(tx.fee for tx in self._transactions.values())

    def clear(self) -> None:
        self._transactions.clear()
        self._arrival_order.clear()

    def to_dict(self) -> dict:
        return {
            "transactions": [tx.to_dict() for tx in self._transactions.values()],
            "arrival_order": self._arrival_order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Mempool:
        mempool = cls()
        for tx_data in data["transactions"]:
            tx = Transaction.from_dict(tx_data)
            mempool._transactions[tx.tx_id] = tx
        mempool._arrival_order = data.get("arrival_order", [])
        return mempool

    def __repr__(self) -> str:
        return (
            f"Mempool({self.size()} txs pendientes, "
            f"fees totales={self.total_fees():.2f})"
        )