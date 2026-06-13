import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.block import Block, BlockHeader
from core.transaction import Transaction, TransactionOutput
from core.utxo_set import UTXOSet
from core.wallet import Wallet


def _make_simple_tx(sender: Wallet, recipient: Wallet, amount: float, fee: float) -> tuple:
    utxo_set = UTXOSet()
    output = TransactionOutput(
        address=sender.address, amount=amount + fee,
        tx_id="seed_tx", index=0
    )
    utxo_set.add_utxo(output)
    tx = Transaction.create(sender, recipient.address, amount, fee, utxo_set)
    return tx, utxo_set


def test_genesis_block():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address, reward=50.0)

    assert genesis.header.index == 0
    assert genesis.header.previous_hash == "0" * 64
    assert len(genesis.transactions) == 1
    assert genesis.transactions[0].is_coinbase
    assert len(genesis.hash) == 64
    print(f"  Genesis: {genesis}")


def test_hash_es_determinista():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address)
    hash1 = genesis.calculate_hash()
    hash2 = genesis.calculate_hash()
    assert hash1 == hash2
    print(f"  Hash determinista: {hash1[:20]}...")


def test_cambio_de_nonce_cambia_hash():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address)
    hash_original = genesis.calculate_hash()

    genesis.header.nonce += 1
    hash_nuevo = genesis.calculate_hash()

    assert hash_original != hash_nuevo
    print(f"  Hash con nonce=0: {hash_original[:16]}...")
    print(f"  Hash con nonce=1: {hash_nuevo[:16]}...")


def test_merkle_root_cambia_si_tx_cambia():
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    carol = Wallet.create("Carol")

    tx1, _ = _make_simple_tx(alice, bob, 10.0, 1.0)
    tx2, _ = _make_simple_tx(alice, carol, 10.0, 1.0)

    merkle_con_bob = Block._compute_merkle_root([tx1])
    merkle_con_carol = Block._compute_merkle_root([tx2])

    assert merkle_con_bob != merkle_con_carol
    print(f"  Merkle tx→Bob:   {merkle_con_bob[:16]}...")
    print(f"  Merkle tx→Carol: {merkle_con_carol[:16]}...")

def test_is_valid_proof_difficulty_1():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address)
    genesis.header.difficulty = 1

    found = False
    for nonce in range(10000):
        genesis.header.nonce = nonce
        genesis.hash = genesis.calculate_hash()
        if genesis.is_valid_proof():
            found = True
            break

    assert found, "No se encontró nonce válido en 10000 intentos con difficulty=1"
    print(f"  PoW encontrado: nonce={genesis.header.nonce}, hash={genesis.hash[:16]}...")


def test_bloque_encadena_con_anterior():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address)

    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    tx, _ = _make_simple_tx(alice, bob, 20.0, 1.0)

    bloque2 = Block.create(
        index=1,
        transactions=[tx],
        previous_hash=genesis.hash,
        difficulty=1,
    )

    assert bloque2.header.previous_hash == genesis.hash
    assert bloque2.header.index == 1
    print(f"  Génesis hash:  {genesis.hash[:16]}...")
    print(f"  Bloque2 prev:  {bloque2.header.previous_hash[:16]}...")


def test_serializacion_bloque():
    miner = Wallet.create("Miner")
    genesis = Block.create_genesis(miner.address)
    d = genesis.to_dict()
    reconstruido = Block.from_dict(d)

    assert reconstruido.hash == genesis.hash
    assert reconstruido.header.index == genesis.header.index
    assert reconstruido.header.merkle_root == genesis.header.merkle_root
    assert len(reconstruido.transactions) == len(genesis.transactions)
    print(f"  Serialización/deserialización: {reconstruido}")


if __name__ == "__main__":
    tests = [
        test_genesis_block,
        test_hash_es_determinista,
        test_cambio_de_nonce_cambia_hash,
        test_merkle_root_cambia_si_tx_cambia,
        test_is_valid_proof_difficulty_1,
        test_bloque_encadena_con_anterior,
        test_serializacion_bloque,
    ]

    print("\n=== Tests block ===\n")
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