import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction, TransactionOutput
from core.utxo_set import UTXOSet
from core.validator import TransactionValidator, BlockValidator, ValidationResult


def _setup():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)
    return blockchain, miner, miner_wallet


def _seed_utxo(utxo_set, address, amount, tx_id="seed"):
    utxo_set.add_utxo(TransactionOutput(
        address=address, amount=amount, tx_id=tx_id, index=0
    ))


def test_tx_valida():
    blockchain, _, _ = _setup()
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed_utxo(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 1.0, blockchain.utxo_set)
    result = TransactionValidator.validate(tx, blockchain.utxo_set)

    assert result.is_valid, result.errors
    print(f"  {result}")


def test_tx_firma_invalida():
    blockchain, _, _ = _setup()
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed_utxo(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 1.0, blockchain.utxo_set)
    tx.inputs[0].signature = "firma_falsa_" + "0" * 100

    result = TransactionValidator.validate(tx, blockchain.utxo_set)
    assert not result.is_valid
    assert any("Firma inválida" in e for e in result.errors)
    print(f"  Errores detectados: {result.errors}")


def test_tx_utxo_inexistente():
    blockchain, _, _ = _setup()
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")

    utxo_temporal = UTXOSet()
    _seed_utxo(utxo_temporal, alice.address, 50.0)
    tx = Transaction.create(alice, bob.address, 20.0, 1.0, utxo_temporal)

    result = TransactionValidator.validate(tx, blockchain.utxo_set)
    assert not result.is_valid
    assert any("no existe en UTXOSet" in e for e in result.errors)
    print(f"  Errores detectados: {result.errors}")


def test_coinbase_valida():
    miner = Wallet.create("Miner")
    tx = Transaction.create_coinbase(miner.address, 50.0, 1)
    result = TransactionValidator.validate_coinbase(tx)
    assert result.is_valid
    print(f"  {result}")


def test_bloque_valido():
    blockchain, miner, _ = _setup()
    block = miner.mine_block(blockchain, [])
    result = BlockValidator.validate_block(block, blockchain)
    assert result.is_valid, result.errors
    print(f"  {result}")


def test_cadena_valida():
    blockchain, miner, _ = _setup()
    for _ in range(2):
        block = miner.mine_block(blockchain, [])
        blockchain.add_block(block)

    result = BlockValidator.validate_chain(blockchain)
    assert result.is_valid, result.errors
    print(f"  Cadena de {blockchain.height} bloques: {result}")


def test_cadena_alterada_detectada():
    blockchain, miner, _ = _setup()
    block = miner.mine_block(blockchain, [])
    blockchain.add_block(block)

    blockchain.chain[0].hash = "hash_manipulado_" + "0" * 48
    result = BlockValidator.validate_chain(blockchain)

    assert not result.is_valid
    print(f"  Alteración detectada: {result.errors}")


if __name__ == "__main__":
    tests = [
        test_tx_valida,
        test_tx_firma_invalida,
        test_tx_utxo_inexistente,
        test_coinbase_valida,
        test_bloque_valido,
        test_cadena_valida,
        test_cadena_alterada_detectada,
    ]

    print("\n=== Tests validator ===\n")
    passed = 0
    for test in tests:
        try:
            print(f"[TEST] {test.__name__}")
            test()
            print(f"  PASSED\n")
            passed += 1
        except AssertionError as e:
            print(f"  FAILED: {e}\n")
        except Exception as e:
            print(f"  ERROR: {type(e).__name__}: {e}\n")

    print(f"=== {passed}/{len(tests)} tests pasaron ===\n")