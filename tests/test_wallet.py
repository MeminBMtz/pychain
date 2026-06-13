import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.wallet import Wallet
from core.crypto_utils import verify_signature


def test_create_wallet():
    wallet = Wallet.create(label="Alice")
    assert len(wallet.private_key_hex) == 64
    assert len(wallet.public_key_hex) == 128
    assert len(wallet.address) == 64
    assert wallet.label == "Alice"
    print(f"  {wallet}")


def test_wallets_son_unicas():
    w1 = Wallet.create("Alice")
    w2 = Wallet.create("Bob")
    assert w1.address != w2.address
    assert w1.private_key_hex != w2.private_key_hex
    print(f"  Alice: {w1.address[:16]}...")
    print(f"  Bob:   {w2.address[:16]}...")


def test_wallet_puede_firmar():
    wallet = Wallet.create("Alice")
    data = "tx:alice->bob:100"
    sig = wallet.sign(data)
    assert len(sig) > 0
    resultado = verify_signature(wallet.public_key_hex, sig, data)
    assert resultado is True
    print(f"  Firma verificada: {resultado}")


def test_to_dict_sin_private_key():
    wallet = Wallet.create("Alice")
    d = wallet.to_dict()
    assert "private_key_hex" not in d
    assert "address" in d
    assert "public_key_hex" in d
    print(f"  Claves expuestas: {list(d.keys())}")


def test_to_dict_con_private_key():
    wallet = Wallet.create("Alice")
    d = wallet.to_dict(include_private=True)
    assert "private_key_hex" in d
    assert d["private_key_hex"] == wallet.private_key_hex
    print(f"  Persistencia incluye clave privada: OK")


def test_from_dict_reconstruye_wallet():
    original = Wallet.create("Bob")
    serialized = original.to_dict(include_private=True)
    reconstruida = Wallet.from_dict(serialized)

    assert reconstruida.address == original.address
    assert reconstruida.public_key_hex == original.public_key_hex
    assert reconstruida.private_key_hex == original.private_key_hex
    assert reconstruida.label == original.label
    print(f"  Wallet reconstruida: {reconstruida}")


def test_wallet_reconstruida_puede_firmar():
    original = Wallet.create("Bob")
    reconstruida = Wallet.from_dict(original.to_dict(include_private=True))

    data = "tx:bob->carol:25"
    sig = reconstruida.sign(data)
    resultado = verify_signature(reconstruida.public_key_hex, sig, data)
    assert resultado is True
    print(f"  Wallet reconstruida firma correctamente: {resultado}")


if __name__ == "__main__":
    tests = [
        test_create_wallet,
        test_wallets_son_unicas,
        test_wallet_puede_firmar,
        test_to_dict_sin_private_key,
        test_to_dict_con_private_key,
        test_from_dict_reconstruye_wallet,
        test_wallet_reconstruida_puede_firmar,
    ]

    print("\n=== Tests wallet ===\n")
    passed = 0
    for test in tests:
        try:
            print(f"[TEST] {test.__name__}")
            test()
            print(f"  PASSED\n")
            passed += 1
        except AssertionError as e:
            print(f"  FAILED: {e}\n")

    print(f"=== {passed}/{len(tests)} tests pasaron ===\n")