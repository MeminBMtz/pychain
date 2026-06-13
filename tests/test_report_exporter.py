import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.transaction import Transaction, TransactionOutput
from storage.report_exporter import ReportExporter

TEST_DIR = "data/test_reports"


def _setup():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    alice = Wallet.create("Alice")
    bob = Wallet.create("Bob")

    blockchain.utxo_set.add_utxo(TransactionOutput(
        address=alice.address, amount=40.0, tx_id="seed", index=0
    ))
    tx = Transaction.create(alice, bob.address, 15.0, 2.0, blockchain.utxo_set)
    block = miner.mine_block(blockchain, [tx])
    blockchain.add_block(block)

    wallets = [miner_wallet, alice, bob]
    return blockchain, wallets


def test_export_json():
    blockchain, wallets = _setup()
    exporter = ReportExporter(TEST_DIR)
    path = exporter.export_json(blockchain, wallets)

    assert os.path.exists(path)
    assert path.endswith(".json")

    import json
    with open(path) as f:
        data = json.load(f)

    assert "summary" in data
    assert "wallets" in data
    assert "blocks" in data
    assert data["summary"]["chain_height"] == blockchain.height
    assert data["summary"]["chain_valid"] is True
    assert len(data["wallets"]) == 3
    print(f"  JSON generado: {path}")
    print(f"  Altura: {data['summary']['chain_height']}")
    print(f"  Wallets: {len(data['wallets'])}")

    os.remove(path)


def test_export_pdf():
    blockchain, wallets = _setup()
    exporter = ReportExporter(TEST_DIR)
    path = exporter.export_pdf(blockchain, wallets)

    assert os.path.exists(path)
    assert path.endswith(".pdf")

    size = os.path.getsize(path)
    assert size > 1000, f"PDF demasiado pequeño: {size} bytes"
    print(f"  PDF generado: {path}")
    print(f"  Tamaño: {size:,} bytes")

    os.remove(path)


def test_reporte_incluye_todos_los_bloques():
    blockchain, wallets = _setup()
    exporter = ReportExporter(TEST_DIR)
    path = exporter.export_json(blockchain, wallets)

    import json
    with open(path) as f:
        data = json.load(f)

    assert len(data["blocks"]) == blockchain.height
    print(f"  Bloques en reporte: {len(data['blocks'])}")

    os.remove(path)


def test_reporte_balances_correctos():
    blockchain, wallets = _setup()
    exporter = ReportExporter(TEST_DIR)
    path = exporter.export_json(blockchain, wallets)

    import json
    with open(path) as f:
        data = json.load(f)

    balance_map = {w["label"]: w["balance"] for w in data["wallets"]}
    assert balance_map["Bob"] == 15.0
    assert balance_map["Alice"] == 23.0     # 40 - 15 - 2
    print(f"  Balances: {balance_map}")

    os.remove(path)


if __name__ == "__main__":
    tests = [
        test_export_json,
        test_export_pdf,
        test_reporte_incluye_todos_los_bloques,
        test_reporte_balances_correctos,
    ]

    print("\n=== Tests report_exporter ===\n")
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