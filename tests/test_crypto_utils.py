import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.crypto_utils import (
    sha256_hash,
    double_sha256,
    generate_keypair,
    public_key_to_address,
    sign,
    verify_signature,
)


def test_sha256_determinista():
    h1 = sha256_hash("hola mundo")
    h2 = sha256_hash("hola mundo")
    assert h1 == h2, "El hash debe ser determinista"
    assert len(h1) == 64, "SHA-256 debe tener 64 chars hex"
    print(f"  SHA-256: {h1[:20]}...")


def test_double_sha256_distinto_de_simple():
    simple = sha256_hash("bitcoin")
    doble = double_sha256("bitcoin")
    assert simple != doble, "Doble SHA-256 debe diferir del simple"
    print(f"  Double SHA-256: {doble[:20]}...")


def test_generate_keypair():
    priv, pub = generate_keypair()
    assert len(priv) == 64, f"Clave privada debe tener 64 chars, tiene {len(priv)}"
    assert len(pub) == 128, f"Clave pública debe tener 128 chars, tiene {len(pub)}"
    print(f"  Private key: {priv[:20]}...")
    print(f"  Public key:  {pub[:20]}...")


def test_claves_unicas():
    priv1, pub1 = generate_keypair()
    priv2, pub2 = generate_keypair()
    assert priv1 != priv2, "Cada wallet debe tener clave privada única"
    assert pub1 != pub2, "Cada wallet debe tener clave pública única"


def test_public_key_to_address():
    _, pub = generate_keypair()
    address = public_key_to_address(pub)
    assert len(address) == 64, "Dirección debe tener 64 chars"
    assert address == public_key_to_address(pub), "Dirección debe ser determinista"
    print(f"  Address: {address[:20]}...")


def test_firma_y_verificacion():
    priv, pub = generate_keypair()
    data = "transaccion:alice->bob:50"

    signature = sign(priv, data)
    assert len(signature) > 0, "Firma no debe estar vacía"

    resultado = verify_signature(pub, signature, data)
    assert resultado is True, "Firma válida debe verificar como True"
    print(f"  Signature: {signature[:20]}...")
    print(f"  Verificación: {resultado}")


def test_firma_datos_alterados():
    priv, pub = generate_keypair()
    data_original = "transaccion:alice->bob:50"
    data_alterado = "transaccion:alice->bob:9999"

    signature = sign(priv, data_original)
    resultado = verify_signature(pub, signature, data_alterado)
    assert resultado is False, "Firma con datos alterados debe retornar False"
    print(f"  Datos alterados detectados: {not resultado}")


def test_firma_clave_incorrecta():
    priv, pub = generate_keypair()
    _, pub_otra = generate_keypair()
    data = "transaccion:alice->bob:50"

    signature = sign(priv, data)
    resultado = verify_signature(pub_otra, signature, data)
    assert resultado is False, "Firma con clave pública incorrecta debe ser False"
    print(f"  Clave incorrecta detectada: {not resultado}")


if __name__ == "__main__":
    tests = [
        test_sha256_determinista,
        test_double_sha256_distinto_de_simple,
        test_generate_keypair,
        test_claves_unicas,
        test_public_key_to_address,
        test_firma_y_verificacion,
        test_firma_datos_alterados,
        test_firma_clave_incorrecta,
    ]

    print("\n=== Tests crypto_utils ===\n")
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