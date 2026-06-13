from __future__ import annotations
from dataclasses import dataclass, field
from typing import List
from core.transaction import Transaction
from core.block import Block
from core.utxo_set import UTXOSet
from core.crypto_utils import verify_signature


@dataclass
class ValidationResult:
    """
    Resultado de una validación con lista detallada de errores.
    is_valid == True solo si errors está vacío.
    """
    is_valid: bool
    errors: List[str] = field(default_factory=list)

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)
        self.is_valid = False

    def __repr__(self) -> str:
        if self.is_valid:
            return "ValidationResult(VÁLIDO)"
        return f"ValidationResult(INVÁLIDO, errores={self.errors})"


class TransactionValidator:
    """
    Valida transacciones contra el UTXOSet actual y las reglas de consenso.
    Todas las reglas se evalúan independientemente para reportar
    todos los problemas en una sola pasada.
    """

    @staticmethod
    def validate(
        tx: Transaction,
        utxo_set: UTXOSet,
        blockchain=None,
    ) -> ValidationResult:
        """
        Valida una transacción normal (no coinbase).
        Retorna ValidationResult con todos los errores encontrados.
        """
        if tx.is_coinbase:
            return TransactionValidator.validate_coinbase(tx)

        result = ValidationResult(is_valid=True)

        TransactionValidator._check_structure(tx, result)
        if not result.is_valid:
            return result

        TransactionValidator._check_inputs_exist(tx, utxo_set, result)
        TransactionValidator._check_signatures(tx, utxo_set, result)
        TransactionValidator._check_no_double_spend(tx, utxo_set, result)
        TransactionValidator._check_amounts_balance(tx, utxo_set, result)

        return result

    @staticmethod
    def validate_coinbase(tx: Transaction) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if not tx.is_coinbase:
            result.add_error("La transacción no es coinbase")
            return result

        if len(tx.inputs) != 0:
            result.add_error(f"Coinbase no debe tener inputs, tiene {len(tx.inputs)}")

        if len(tx.outputs) == 0:
            result.add_error("Coinbase debe tener al menos un output")

        if any(o.amount <= 0 for o in tx.outputs):
            result.add_error("Coinbase outputs deben ser positivos")

        return result

    @staticmethod
    def _check_structure(tx: Transaction, result: ValidationResult) -> None:
        if not tx.tx_id:
            result.add_error("tx_id está vacío")

        if not tx.sender_address:
            result.add_error("sender_address está vacío")

        if not tx.sender_public_key:
            result.add_error("sender_public_key está vacío")

        if len(tx.inputs) == 0:
            result.add_error("La transacción no tiene inputs")

        if len(tx.outputs) == 0:
            result.add_error("La transacción no tiene outputs")

        for out in tx.outputs:
            if out.amount <= 0:
                result.add_error(
                    f"Output a {out.address[:12]}... tiene amount inválido: {out.amount}"
                )

        if tx.fee < 0:
            result.add_error(f"Fee no puede ser negativo: {tx.fee}")

    @staticmethod
    def _check_inputs_exist(
        tx: Transaction,
        utxo_set: UTXOSet,
        result: ValidationResult,
    ) -> None:
        for inp in tx.inputs:
            if not utxo_set.has_utxo(inp.utxo_key()):
                result.add_error(
                    f"Input {inp.utxo_key()} no existe en UTXOSet "
                    f"(ya gastado o nunca existió)"
                )

    @staticmethod
    def _check_signatures(
        tx: Transaction,
        utxo_set: UTXOSet,
        result: ValidationResult,
    ) -> None:
        sign_data = tx._signable_data()
        for i, inp in enumerate(tx.inputs):
            if not inp.signature:
                result.add_error(f"Input {i} no tiene firma")
                continue

            valid = verify_signature(
                tx.sender_public_key,
                inp.signature,
                sign_data,
            )
            if not valid:
                result.add_error(f"Firma inválida en input {i}")

    @staticmethod
    def _check_no_double_spend(
        tx: Transaction,
        utxo_set: UTXOSet,
        result: ValidationResult,
    ) -> None:
        seen_keys = set()
        for inp in tx.inputs:
            key = inp.utxo_key()
            if key in seen_keys:
                result.add_error(f"Double-spend detectado: {key} aparece dos veces")
            seen_keys.add(key)

    @staticmethod
    def _check_amounts_balance(
        tx: Transaction,
        utxo_set: UTXOSet,
        result: ValidationResult,
    ) -> None:
        total_input = sum(
            utxo_set._utxos[inp.utxo_key()].amount
            for inp in tx.inputs
            if utxo_set.has_utxo(inp.utxo_key())
        )
        total_output = sum(o.amount for o in tx.outputs)
        expected = total_output + tx.fee

        if abs(total_input - expected) > 1e-9:
            result.add_error(
                f"Balance no cuadra: inputs={total_input}, "
                f"outputs={total_output}, fee={tx.fee}, "
                f"esperado={expected}"
            )


class BlockValidator:
    """
    Valida bloques y la cadena completa contra las reglas de consenso.
    """

    @staticmethod
    def validate_block(block: Block, blockchain) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        last = blockchain.last_block
        if block.header.index != last.header.index + 1:
            result.add_error(
                f"Índice inválido: esperado {last.header.index + 1}, "
                f"recibido {block.header.index}"
            )

        if block.header.previous_hash != last.hash:
            result.add_error("previous_hash no encadena con el último bloque")

        if block.hash != block.calculate_hash():
            result.add_error("El hash del bloque no coincide con su contenido")

        if not block.is_valid_proof():
            result.add_error(
                f"Hash no cumple dificultad {block.header.difficulty}: {block.hash[:20]}..."
            )

        if not block.transactions:
            result.add_error("El bloque no tiene transacciones")
        elif not block.transactions[0].is_coinbase:
            result.add_error("La primera transacción debe ser coinbase")

        for tx in block.transactions[1:]:
            tx_result = TransactionValidator.validate(tx, blockchain.utxo_set)
            if not tx_result.is_valid:
                for err in tx_result.errors:
                    result.add_error(f"TX {tx.tx_id[:8]}...: {err}")

        return result

    @staticmethod
    def validate_chain(blockchain) -> ValidationResult:
        result = ValidationResult(is_valid=True)

        if not blockchain.chain:
            result.add_error("La cadena está vacía")
            return result

        for i in range(1, len(blockchain.chain)):
            current = blockchain.chain[i]
            previous = blockchain.chain[i - 1]

            if current.hash != current.calculate_hash():
                result.add_error(f"Hash inválido en bloque #{i}")

            if current.header.previous_hash != previous.hash:
                result.add_error(
                    f"Bloque #{i} no encadena con bloque #{i-1}"
                )

            if not current.is_valid_proof():
                result.add_error(f"Bloque #{i} no cumple dificultad")

        return result