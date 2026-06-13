import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction, TransactionOutput
from core.utxo_set import UTXOSet


def _setup() -> tuple:
    """Helper: blockchain con génesis + wallets listos."""
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)
    return blockchain, miner, miner_wallet


def test_genesis_inicializa_correctamente():
    blockchain, _, miner_wallet = _setup()
    assert blockchain.height == 1
    assert blockchain.chain[0].header.index == 0
    assert blockchain.get_balance(miner_wallet.address) == 50.0
    print(f"  Altura: {blockchain.height}")
    print(f"  Balance minero: {blockchain.get_balance(miner_wallet.address)}")


def test_minar_bloque_vacio():
    blockchain, miner, miner_wallet = _setup()
    balance_antes = blockchain.get_balance(miner_wallet.address)

    block = miner.mine_block(blockchain, [])
    blockchain.add_block(block)

    assert blockchain.height == 2
    assert blockchain.get_balance(miner_wallet.address) == balance_antes + 50.0
    print(f"  Nuevo height: {blockchain.height}")
    print(f"  Balance minero: {blockchain.get_balance(miner_wallet.address)}")


def test_minar_con_transaccion():
    blockchain, miner, miner_wallet = _setup()
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")

    utxo_set = blockchain.utxo_set
    output = TransactionOutput(
        address=alice.address, amount=30.0,
        tx_id="seed", index=0
    )
    utxo_set.add_utxo(output)

    tx = Transaction.create(alice, bob.address, 20.0, 2.0, utxo_set)
    block = miner.mine_block(blockchain, [tx])
    blockchain.add_block(block)

    assert blockchain.get_balance(bob.address) == 20.0
    assert blockchain.get_balance(alice.address) == 8.0    # 30 - 20 - 2
    print(f"  Bob:   {blockchain.get_balance(bob.address)}")
    print(f"  Alice: {blockchain.get_balance(alice.address)}")


def test_fees_van_al_minero():
    blockchain, miner, miner_wallet = _setup()
    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")

    utxo_set = blockchain.utxo_set
    utxo_set.add_utxo(TransactionOutput(
        address=alice.address, amount=50.0,
        tx_id="seed2", index=0
    ))

    fee = 5.0
    tx = Transaction.create(alice, bob.address, 20.0, fee, utxo_set)
    balance_minero_antes = blockchain.get_balance(miner_wallet.address)

    block = miner.mine_block(blockchain, [tx])
    blockchain.add_block(block)

    balance_minero_despues = blockchain.get_balance(miner_wallet.address)
    ganancia = balance_minero_despues - balance_minero_antes
    assert ganancia == blockchain.mining_reward + fee
    print(f"  Minero ganó: {ganancia} (reward={blockchain.mining_reward} + fee={fee})")


def test_hash_cumple_dificultad():
    blockchain, miner, _ = _setup()
    block = miner.mine_block(blockchain, [])
    target = "0" * blockchain.difficulty
    assert block.hash.startswith(target)
    print(f"  Hash minado: {block.hash[:20]}...")
    print(f"  Nonce usado: {block.header.nonce}")


def test_cadena_valida():
    blockchain, miner, _ = _setup()
    block1 = miner.mine_block(blockchain, [])
    blockchain.add_block(block1)
    block2 = miner.mine_block(blockchain, [])
    blockchain.add_block(block2)

    assert blockchain.is_chain_valid() is True
    print(f"  Cadena de {blockchain.height} bloques es válida")


def test_cadena_invalida_si_se_altera_bloque():
    blockchain, miner, _ = _setup()
    block = miner.mine_block(blockchain, [])
    blockchain.add_block(block)

    blockchain.chain[0].header.nonce = 99999
    blockchain.chain[0].hash = "hash_falso_" + "0" * 53

    assert blockchain.is_chain_valid() is False
    print(f"  Alteración detectada: cadena inválida")


def test_historial_transacciones():
    blockchain, miner, miner_wallet = _setup()
    alice = Wallet.create("Alice")

    blockchain.utxo_set.add_utxo(TransactionOutput(
        address=alice.address, amount=40.0,
        tx_id="seed3", index=0
    ))
    tx = Transaction.create(
        alice, miner_wallet.address, 10.0, 1.0, blockchain.utxo_set
    )
    block = miner.mine_block(blockchain, [tx])
    blockchain.add_block(block)

    historial = blockchain.get_transactions_for_address(alice.address)
    assert len(historial) >= 1
    print(f"  Txs de Alice: {len(historial)}")


if __name__ == "__main__":
    tests = [
        test_genesis_inicializa_correctamente,
        test_minar_bloque_vacio,
        test_minar_con_transaccion,
        test_fees_van_al_minero,
        test_hash_cumple_dificultad,
        test_cadena_valida,
        test_cadena_invalida_si_se_altera_bloque,
        test_historial_transacciones,
    ]

    print("\n=== Tests blockchain + miner ===\n")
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