from __future__ import annotations
from typing import Dict, List
from core.transaction import Transaction, TransactionOutput


class UTXOSet:
    """
    Índice de todos los TransactionOutputs no gastados en la blockchain.

    Estructura interna:
        _utxos: Dict[str, TransactionOutput]
        clave = "tx_id:output_index"  (el utxo_key)

    Responsabilidades:
        - Responder cuánto balance tiene una dirección (derivado, no almacenado)
        - Proveer UTXOs para construir nuevas transacciones
        - Aplicar transacciones confirmadas (gastar + crear UTXOs)
        - Prevenir double-spending
    """

    def __init__(self):
        self._utxos: Dict[str, TransactionOutput] = {}

    def add_utxo(self, output: TransactionOutput) -> None:
        """Registra un output como no gastado."""
        self._utxos[output.utxo_key()] = output

    def spend_utxo(self, utxo_key: str) -> None:
        """
        Marca un UTXO como gastado eliminándolo del índice.
        Si no existe, lanza KeyError — síntoma de double-spend o estado inválido.
        """
        if utxo_key not in self._utxos:
            raise KeyError(f"UTXO no encontrado o ya gastado: {utxo_key}")
        del self._utxos[utxo_key]

    def has_utxo(self, utxo_key: str) -> bool:
        """Verifica si un UTXO existe y no ha sido gastado."""
        return utxo_key in self._utxos

    def get_utxos(self, address: str) -> List[TransactionOutput]:
        """
        Retorna todos los UTXOs que pertenecen a una dirección.
        Desde aquí se deriva el balance — nunca se almacena directamente.
        """
        return [
            utxo for utxo in self._utxos.values()
            if utxo.address == address
        ]

    def get_balance(self, address: str) -> float:
        """
        Calcula el balance derivándolo de los UTXOs.
        Balance = suma de todos los outputs no gastados de esa dirección.
        """
        return sum(utxo.amount for utxo in self.get_utxos(address))

    def apply_transaction(self, tx: Transaction) -> None:
        """
        Aplica una transacción confirmada al UTXOSet:
        1. Elimina los UTXOs que los inputs consumen (gastar)
        2. Agrega los outputs nuevos como UTXOs disponibles (crear)
        Las coinbase no tienen inputs, solo crean UTXOs nuevos.
        """
        for inp in tx.inputs:
            self.spend_utxo(inp.utxo_key())

        for output in tx.outputs:
            self.add_utxo(output)

    def apply_block_transactions(self, transactions: List[Transaction]) -> None:
        """Aplica todas las transacciones de un bloque en orden."""
        for tx in transactions:
            self.apply_transaction(tx)

    def to_dict(self) -> dict:
        return {key: utxo.to_dict() for key, utxo in self._utxos.items()}

    @classmethod
    def from_dict(cls, data: dict) -> UTXOSet:
        utxo_set = cls()
        for utxo_data in data.values():
            output = TransactionOutput.from_dict(utxo_data)
            utxo_set.add_utxo(output)
        return utxo_set

    def __len__(self) -> int:
        return len(self._utxos)

    def __repr__(self) -> str:
        return f"UTXOSet({len(self._utxos)} UTXOs no gastados)"