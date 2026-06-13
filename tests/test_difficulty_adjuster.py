import sys
import os
import time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.blockchain import Blockchain
from core.miner import Miner
from core.difficulty_adjuster import DifficultyAdjuster


def _mine_n_blocks(blockchain, miner, n):
    for _ in range(n):
        block = miner.mine_block(blockchain, [])
        blockchain.add_block(block)


def test_should_adjust_false_al_inicio():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    assert not DifficultyAdjuster.should_adjust(blockchain)
    print(f"  Height {blockchain.height}: no ajusta")


def test_should_adjust_true_en_intervalo():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    interval = DifficultyAdjuster.ADJUSTMENT_INTERVAL
    _mine_n_blocks(blockchain, miner, interval - 1)

    assert DifficultyAdjuster.should_adjust(blockchain)
    print(f"  Height {blockchain.height}: debe ajustar")


def test_dificultad_sube_si_minado_rapido():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    blockchain.difficulty = 1   # dificultad baja = minado muy rápido
    miner = Miner(miner_wallet)

    interval = DifficultyAdjuster.ADJUSTMENT_INTERVAL
    dificultad_antes = blockchain.difficulty

    _mine_n_blocks(blockchain, miner, interval - 1)

    nueva = DifficultyAdjuster.calculate_new_difficulty(blockchain)
    assert nueva >= dificultad_antes, f"Esperaba subir o mantener, got {nueva}"
    print(f"  Dificultad: {dificultad_antes} → {nueva} (minado rápido)")


def test_dificultad_respeta_minimo():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    blockchain.difficulty = 1
    miner = Miner(miner_wallet)

    for block in blockchain.chain:
        block.header.timestamp -= 999999

    interval = DifficultyAdjuster.ADJUSTMENT_INTERVAL
    _mine_n_blocks(blockchain, miner, interval - 1)

    nueva = DifficultyAdjuster.calculate_new_difficulty(blockchain)
    assert nueva >= DifficultyAdjuster.MIN_DIFFICULTY
    print(f"  Dificultad mínima respetada: {nueva}")


def test_dificultad_respeta_maximo():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)

    # Minamos con dificultad baja para que sea rápido
    blockchain.difficulty = 1
    interval = DifficultyAdjuster.ADJUSTMENT_INTERVAL
    _mine_n_blocks(blockchain, miner, interval - 1)

    # Forzamos dificultad al máximo y verificamos que calculate no la sube más
    blockchain.difficulty = DifficultyAdjuster.MAX_DIFFICULTY
    nueva = DifficultyAdjuster.calculate_new_difficulty(blockchain)
    assert nueva <= DifficultyAdjuster.MAX_DIFFICULTY
    print(f"  Dificultad máxima respetada: {nueva}")


def test_get_adjustment_info():
    miner_wallet = Wallet.create("Miner")
    blockchain = Blockchain.create(miner_wallet)
    miner = Miner(miner_wallet)
    _mine_n_blocks(blockchain, miner, 2)

    info = DifficultyAdjuster.get_adjustment_info(blockchain)
    assert "current_difficulty" in info
    assert "blocks_until_adjustment" in info
    assert "avg_block_time_seconds" in info
    print(f"  Info: dificultad={info['current_difficulty']}, "
          f"próximo ajuste en {info['blocks_until_adjustment']} bloques, "
          f"tiempo promedio={info['avg_block_time_seconds']:.2f}s")


if __name__ == "__main__":
    tests = [
        test_should_adjust_false_al_inicio,
        test_should_adjust_true_en_intervalo,
        test_dificultad_sube_si_minado_rapido,
        test_dificultad_respeta_minimo,
        test_dificultad_respeta_maximo,
        test_get_adjustment_info,
    ]

    print("\n=== Tests difficulty_adjuster ===\n")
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