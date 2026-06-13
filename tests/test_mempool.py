import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction, TransactionOutput
from core.utxo_set import UTXOSet
from core.mempool import Mempool


def _seed(utxo_set, address, amount, tx_id="seed"):
    utxo_set.add_utxo(TransactionOutput(
        address=address, amount=amount, tx_id=tx_id, index=0
    ))


def test_agregar_tx_valida():
    mempool = Mempool()
    blockchain = Blockchain.create(Wallet.create("Miner"))
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 2.0, blockchain.utxo_set)
    result = mempool.add_transaction(tx, blockchain.utxo_set)

    assert result.is_valid
    assert mempool.size() == 1
    print(f"  {mempool}")


def test_rechazar_tx_invalida():
    mempool = Mempool()
    blockchain = Blockchain.create(Wallet.create("Miner"))
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")

    utxo_temp = UTXOSet()
    _seed(utxo_temp, alice.address, 50.0)
    tx = Transaction.create(alice, bob.address, 20.0, 1.0, utxo_temp)

    result = mempool.add_transaction(tx, blockchain.utxo_set)
    assert not result.is_valid
    assert mempool.size() == 0
    print(f"  Rechazada: {result.errors[0]}")


def test_rechazar_duplicado():
    mempool = Mempool()
    blockchain = Blockchain.create(Wallet.create("Miner"))
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 1.0, blockchain.utxo_set)
    mempool.add_transaction(tx, blockchain.utxo_set)
    result = mempool.add_transaction(tx, blockchain.utxo_set)

    assert not result.is_valid
    assert mempool.size() == 1
    print(f"  Duplicado rechazado: {result.errors[0]}")


def test_prioridad_por_fee():
    mempool = Mempool()
    miner = Wallet.create("Miner")
    blockchain = Blockchain.create(miner)

    wallets = [Wallet.create(f"W{i}") for i in range(3)]
    fees = [5.0, 1.0, 10.0]

    for i, (w, fee) in enumerate(zip(wallets, fees)):
        _seed(blockchain.utxo_set, w.address, 50.0, f"seed_{i}")
        tx = Transaction.create(w, miner.address, 10.0, fee, blockchain.utxo_set)
        mempool.add_transaction(tx, blockchain.utxo_set)

    txs = mempool.get_transactions(strategy="fee")
    tx_fees = [tx.fee for tx in txs]
    assert tx_fees == sorted(tx_fees, reverse=True)
    print(f"  Fees en orden: {tx_fees}")


def test_prioridad_fifo():
    mempool = Mempool()
    miner = Wallet.create("Miner")
    blockchain = Blockchain.create(miner)

    wallets = [Wallet.create(f"W{i}") for i in range(3)]
    tx_ids = []

    for i, w in enumerate(wallets):
        _seed(blockchain.utxo_set, w.address, 50.0, f"seed_{i}")
        tx = Transaction.create(w, miner.address, 10.0, float(i+1), blockchain.utxo_set)
        mempool.add_transaction(tx, blockchain.utxo_set)
        tx_ids.append(tx.tx_id)

    txs = mempool.get_transactions(strategy="fifo")
    assert [tx.tx_id for tx in txs] == tx_ids
    print(f"  FIFO preservado: {len(txs)} txs en orden de llegada")


def test_remove_confirmed():
    mempool = Mempool()
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 1.0, blockchain.utxo_set)
    mempool.add_transaction(tx, blockchain.utxo_set)
    assert mempool.size() == 1

    txs_para_minar = mempool.get_transactions()
    block = miner.mine_block(blockchain, txs_para_minar)
    blockchain.add_block(block)
    mempool.remove_confirmed(block)

    assert mempool.size() == 0
    print(f"  Mempool tras confirmar bloque: {mempool}")


def test_serializacion_mempool():
    mempool = Mempool()
    blockchain = Blockchain.create(Wallet.create("Miner"))
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")
    _seed(blockchain.utxo_set, alice.address, 50.0)

    tx = Transaction.create(alice, bob.address, 20.0, 3.0, blockchain.utxo_set)
    mempool.add_transaction(tx, blockchain.utxo_set)

    d = mempool.to_dict()
    reconstruida = Mempool.from_dict(d)

    assert reconstruida.size() == mempool.size()
    assert reconstruida.has_transaction(tx.tx_id)
    print(f"  Serialización: {reconstruida}")


if __name__ == "__main__":
    tests = [
        test_agregar_tx_valida,
        test_rechazar_tx_invalida,
        test_rechazar_duplicado,
        test_prioridad_por_fee,
        test_prioridad_fifo,
        test_remove_confirmed,
        test_serializacion_mempool,
    ]

    print("\n=== Tests mempool ===\n")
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