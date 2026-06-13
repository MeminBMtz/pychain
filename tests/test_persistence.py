import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction, TransactionOutput
from storage.persistence import PersistenceManager

TEST_DATA_DIR = "data/test_persistence"


def _cleanup(pm: PersistenceManager):
    pm.delete_state()


def test_guardar_y_cargar_blockchain():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    block = miner.mine_block(blockchain, [])
    blockchain.add_block(block)

    pm.save_blockchain(blockchain)
    assert pm.state_exists()

    cargada = pm.load_blockchain()
    assert cargada is not None
    assert cargada.height == blockchain.height
    assert cargada.chain[-1].hash == blockchain.chain[-1].hash
    print(f"  Guardada altura {blockchain.height}, cargada altura {cargada.height}")

    _cleanup(pm)


def test_utxos_se_preservan():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)

    balance_original = blockchain.get_balance(miner_wallet.address)
    pm.save_blockchain(blockchain)

    cargada = pm.load_blockchain()
    balance_cargado = cargada.get_balance(miner_wallet.address)

    assert balance_original == balance_cargado
    print(f"  Balance preservado: {balance_cargado}")

    _cleanup(pm)


def test_cadena_valida_tras_carga():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    for _ in range(2):
        block = miner.mine_block(blockchain, [])
        blockchain.add_block(block)

    pm.save_blockchain(blockchain)
    cargada = pm.load_blockchain()

    assert cargada.is_chain_valid() is True
    print(f"  Cadena de {cargada.height} bloques válida tras carga")

    _cleanup(pm)


def test_guardar_y_cargar_wallets():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    wallets = [Wallet.create("Alice"), Wallet.create("Bob"), Wallet.create("Carol")]
    pm.save_wallets(wallets)

    cargadas = pm.load_wallets()
    assert len(cargadas) == 3

    for original, cargada in zip(wallets, cargadas):
        assert original.address == cargada.address
        assert original.private_key_hex == cargada.private_key_hex
        assert original.label == cargada.label

    print(f"  {len(cargadas)} wallets preservadas correctamente")

    _cleanup(pm)


def test_load_sin_estado_retorna_none():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    resultado = pm.load_blockchain()
    assert resultado is None
    print(f"  Sin estado retorna: {resultado}")


def test_load_wallets_sin_archivo_retorna_lista_vacia():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    wallets = pm.load_wallets()
    assert wallets == []
    print(f"  Sin wallets retorna: {wallets}")


def test_continuar_minando_tras_carga():
    pm = PersistenceManager(TEST_DATA_DIR)
    _cleanup(pm)

    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    pm.save_blockchain(blockchain)
    blockchain_cargada = pm.load_blockchain()

    block = miner.mine_block(blockchain_cargada, [])
    blockchain_cargada.add_block(block)

    assert blockchain_cargada.height == 2
    assert blockchain_cargada.is_chain_valid()
    print(f"  Minado exitoso tras carga. Height: {blockchain_cargada.height}")

    _cleanup(pm)


if __name__ == "__main__":
    tests = [
        test_guardar_y_cargar_blockchain,
        test_utxos_se_preservan,
        test_cadena_valida_tras_carga,
        test_guardar_y_cargar_wallets,
        test_load_sin_estado_retorna_none,
        test_load_wallets_sin_archivo_retorna_lista_vacia,
        test_continuar_minando_tras_carga,
    ]

    print("\n=== Tests persistence ===\n")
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