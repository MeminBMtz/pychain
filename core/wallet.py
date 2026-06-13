from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional
from core.crypto_utils import generate_keypair, public_key_to_address, sign


@dataclass
class Wallet:
    """
    Representa la identidad criptográfica de un participante.

    Atributos:
        private_key_hex: Clave privada ECDSA. Nunca se expone en la UI.
        public_key_hex:  Clave pública ECDSA. Se comparte libremente.
        address:         Dirección pública derivada de SHA-256(public_key).
        label:           Nombre legible opcional (ej: "Alice").
    """
    private_key_hex: str
    public_key_hex: str
    address: str
    label: str = "wallet"

    @classmethod
    def create(cls, label: str = "wallet") -> Wallet:
        """
        Factory method: genera un par de claves nuevo y construye la Wallet.
        Uso: Wallet.create(label="Alice")
        """
        private_key_hex, public_key_hex = generate_keypair()
        address = public_key_to_address(public_key_hex)
        return cls(
            private_key_hex=private_key_hex,
            public_key_hex=public_key_hex,
            address=address,
            label=label,
        )

    def sign(self, data: str) -> str:
        """
        Firma un string con la clave privada de esta wallet.
        Retorna signature_hex.
        """
        return sign(self.private_key_hex, data)

    def to_dict(self, include_private: bool = False) -> dict:
        """
        Serializa la wallet a diccionario.
        Por defecto NO incluye la clave privada — seguro para logs y UI.
        Usar include_private=True solo para persistencia local.
        """
        data = {
            "label": self.label,
            "address": self.address,
            "public_key_hex": self.public_key_hex,
        }
        if include_private:
            data["private_key_hex"] = self.private_key_hex
        return data

    @classmethod
    def from_dict(cls, data: dict) -> Wallet:
        """
        Reconstruye una Wallet desde un diccionario (cargado de JSON).
        Requiere que el dict incluya private_key_hex.
        """
        return cls(
            private_key_hex=data["private_key_hex"],
            public_key_hex=data["public_key_hex"],
            address=data["address"],
            label=data.get("label", "wallet"),
        )

    def __repr__(self) -> str:
        return f"Wallet(label='{self.label}', address={self.address[:12]}...)"