import hashlib
import binascii
from ecdsa import SigningKey, VerifyingKey, SECP256k1, BadSignatureError


def sha256_hash(data: str) -> str:
    """
    Calcula SHA-256 de un string y retorna hex string.
    Uso: hashing de bloques, transacciones, datos generales.
    """
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


def double_sha256(data: str) -> str:
    """
    Doble SHA-256, igual que Bitcoin.
    Uso: hash final de bloques para mayor seguridad.
    """
    first = hashlib.sha256(data.encode('utf-8')).digest()
    return hashlib.sha256(first).hexdigest()


def generate_keypair() -> tuple:
    """
    Genera un par de claves ECDSA usando la curva secp256k1 (igual que Bitcoin).
    Retorna: (private_key_hex, public_key_hex)
    """
    private_key = SigningKey.generate(curve=SECP256k1)
    public_key = private_key.get_verifying_key()

    private_key_hex = private_key.to_string().hex()
    public_key_hex = public_key.to_string().hex()

    return private_key_hex, public_key_hex


def public_key_to_address(public_key_hex: str) -> str:
    """
    Deriva una dirección a partir de la clave pública.
    Proceso: public_key_bytes -> SHA-256 -> hex string (64 chars).
    Esta dirección es el identificador público de una wallet.
    """
    public_key_bytes = bytes.fromhex(public_key_hex)
    address = hashlib.sha256(public_key_bytes).hexdigest()
    return address


def sign(private_key_hex: str, data: str) -> str:
    """
    Firma datos con una clave privada ECDSA.
    Internamente hashea los datos antes de firmar.
    Retorna: signature_hex
    """
    private_key_bytes = bytes.fromhex(private_key_hex)
    signing_key = SigningKey.from_string(private_key_bytes, curve=SECP256k1)

    data_hash = hashlib.sha256(data.encode('utf-8')).digest()
    signature = signing_key.sign(data_hash)

    return signature.hex()


def verify_signature(public_key_hex: str, signature_hex: str, data: str) -> bool:
    """
    Verifica que una firma corresponde a los datos y clave pública dadas.
    Retorna True si válida, False si inválida o manipulada.
    Nunca lanza excepción — captura BadSignatureError internamente.
    """
    try:
        public_key_bytes = bytes.fromhex(public_key_hex)
        signature_bytes = bytes.fromhex(signature_hex)

        verifying_key = VerifyingKey.from_string(public_key_bytes, curve=SECP256k1)

        data_hash = hashlib.sha256(data.encode('utf-8')).digest()
        verifying_key.verify(signature_bytes, data_hash)

        return True
    except BadSignatureError:
        return False
    except Exception:
        return False