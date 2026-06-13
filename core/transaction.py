from __future__ import annotations
import json
import uuid
from dataclasses import dataclass, field
from typing import List, Optional
from core.crypto_utils import sha256_hash, verify_signature


@dataclass
class TransactionOutput:
    """
    Representa una cantidad de moneda asignada a una dirección.
    Es la unidad básica de valor en el modelo UTXO.
    """
    address: str        # dirección del receptor/dueño
    amount: float       # cantidad en monedas
    tx_id: str = ""     # tx a la que pertenece (se asigna al crear la tx)
    index: int = 0      # posición dentro de la tx (0, 1, 2...)

    def utxo_key(self) -> str:
        """Clave única para identificar este output en el UTXOSet."""
        return f"{self.tx_id}:{self.index}"

    def to_dict(self) -> dict:
        return {
            "address": self.address,
            "amount": self.amount,
            "tx_id": self.tx_id,
            "index": self.index,
        }

    @classmethod
    def from_dict(cls, data: dict) -> TransactionOutput:
        return cls(**data)


@dataclass
class TransactionInput:
    """
    Referencia a un TransactionOutput anterior que se va a consumir.
    Un input "gasta" un UTXO existente.
    """
    tx_id: str          # id de la transacción que creó el output
    output_index: int   # índice del output dentro de esa tx
    signature: str = "" # firma del dueño (se agrega al construir la tx)

    def utxo_key(self) -> str:
        """Clave del UTXO que este input consume."""
        return f"{self.tx_id}:{self.output_index}"

    def to_dict(self) -> dict:
        return {
            "tx_id": self.tx_id,
            "output_index": self.output_index,
            "signature": self.signature,
        }

    @classmethod
    def from_dict(cls, data: dict) -> TransactionInput:
        return cls(**data)


@dataclass
class Transaction:
    """
    Agrupa inputs (UTXOs consumidos) y outputs (UTXOs creados).
    El sender firma los datos de la transacción para probar autoría.
    """
    tx_id: str
    sender_address: str
    sender_public_key: str
    inputs: List[TransactionInput]
    outputs: List[TransactionOutput]
    fee: float = 0.0
    is_coinbase: bool = False   # True solo para la recompensa del minero

    @classmethod
    def create(
        cls,
        sender_wallet,
        recipient_address: str,
        amount: float,
        fee: float,
        utxo_set,
    ) -> Transaction:
        """
        Factory method: construye una transacción completa con cambio.

        Pasos:
        1. Selecciona UTXOs del sender hasta cubrir amount + fee
        2. Construye inputs apuntando a esos UTXOs
        3. Construye output para el recipient
        4. Construye output de cambio para el sender (si sobra)
        5. Firma cada input con la clave privada del sender
        """
        available_utxos = utxo_set.get_utxos(sender_wallet.address)
        total_available = sum(u.amount for u in available_utxos)
        total_needed = amount + fee

        if total_available < total_needed:
            raise ValueError(
                f"Fondos insuficientes. "
                f"Disponible: {total_available}, Necesario: {total_needed}"
            )

        tx_id = str(uuid.uuid4())

        inputs = [
            TransactionInput(tx_id=utxo.tx_id, output_index=utxo.index)
            for utxo in available_utxos
        ]

        outputs = []
        recipient_output = TransactionOutput(
            address=recipient_address,
            amount=amount,
            tx_id=tx_id,
            index=0,
        )
        outputs.append(recipient_output)

        change = total_available - total_needed
        if change > 0:
            change_output = TransactionOutput(
                address=sender_wallet.address,
                amount=change,
                tx_id=tx_id,
                index=1,
            )
            outputs.append(change_output)

        tx = cls(
            tx_id=tx_id,
            sender_address=sender_wallet.address,
            sender_public_key=sender_wallet.public_key_hex,
            inputs=inputs,
            outputs=outputs,
            fee=fee,
            is_coinbase=False,
        )

        sign_data = tx._signable_data()
        for inp in tx.inputs:
            inp.signature = sender_wallet.sign(sign_data)

        return tx

    @classmethod
    def create_coinbase(
        cls,
        miner_address: str,
        reward: float,
        block_height: int,
    ) -> Transaction:
        """
        Crea la transacción especial de recompensa al minero.
        No consume ningún UTXO — es dinero nuevo que entra al sistema.
        """
        tx_id = sha256_hash(f"coinbase:{miner_address}:{block_height}")
        output = TransactionOutput(
            address=miner_address,
            amount=reward,
            tx_id=tx_id,
            index=0,
        )
        return cls(
            tx_id=tx_id,
            sender_address="COINBASE",
            sender_public_key="",
            inputs=[],
            outputs=[output],
            fee=0.0,
            is_coinbase=True,
        )

    def _signable_data(self) -> str:
        """
        Datos canónicos que se firman. No incluye las firmas mismas.
        Determinista: misma tx → mismo string → misma firma.
        """
        data = {
            "tx_id": self.tx_id,
            "sender_address": self.sender_address,
            "inputs": [
                {"tx_id": i.tx_id, "output_index": i.output_index}
                for i in self.inputs
            ],
            "outputs": [o.to_dict() for o in self.outputs],
            "fee": self.fee,
        }
        return json.dumps(data, sort_keys=True)

    def to_dict(self) -> dict:
        return {
            "tx_id": self.tx_id,
            "sender_address": self.sender_address,
            "sender_public_key": self.sender_public_key,
            "inputs": [i.to_dict() for i in self.inputs],
            "outputs": [o.to_dict() for o in self.outputs],
            "fee": self.fee,
            "is_coinbase": self.is_coinbase,
        }

    @classmethod
    def from_dict(cls, data: dict) -> Transaction:
        return cls(
            tx_id=data["tx_id"],
            sender_address=data["sender_address"],
            sender_public_key=data["sender_public_key"],
            inputs=[TransactionInput.from_dict(i) for i in data["inputs"]],
            outputs=[TransactionOutput.from_dict(o) for o in data["outputs"]],
            fee=data["fee"],
            is_coinbase=data["is_coinbase"],
        )

    def __repr__(self) -> str:
        return (
            f"Transaction(id={self.tx_id[:8]}..., "
            f"from={self.sender_address[:8]}..., "
            f"outputs={len(self.outputs)}, fee={self.fee})"
        )