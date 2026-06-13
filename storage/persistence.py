from __future__ import annotations
import json
import os
from pathlib import Path
from typing import List, Optional

from core.blockchain import Blockchain
from core.utxo_set import UTXOSet
from core.wallet import Wallet
from core.mempool import Mempool

class PersistenceManager:
    """
    Maneja la serialización y deserialización del estado completo
    de la blockchain hacia y desde archivos JSON.

    Archivos generados:
        data/blockchain.json  — cadena de bloques
        data/utxos.json       — UTXOSet actual
        data/wallets.json     — wallets del nodo
    """

    BLOCKCHAIN_FILE = "blockchain.json"
    UTXOS_FILE = "utxos.json"
    WALLETS_FILE = "wallets.json"
    MEMPOOL_FILE = "mempool.json"

    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)

    def _path(self, filename: str) -> Path:
        return self.data_dir / filename

    def state_exists(self) -> bool:
        """Retorna True si existe una blockchain guardada previamente."""
        return (
            self._path(self.BLOCKCHAIN_FILE).exists()
            and self._path(self.UTXOS_FILE).exists()
        )

    def save_blockchain(self, blockchain: Blockchain) -> None:
        """
        Persiste la blockchain y el UTXOSet actual.
        Ambos se guardan atómicamente (primero blockchain, luego utxos).
        """
        blockchain_data = blockchain.to_dict()
        with open(self._path(self.BLOCKCHAIN_FILE), "w") as f:
            json.dump(blockchain_data, f, indent=2)

        utxo_data = blockchain.utxo_set.to_dict()
        with open(self._path(self.UTXOS_FILE), "w") as f:
            json.dump(utxo_data, f, indent=2)

    def load_blockchain(self) -> Optional[Blockchain]:
        """
        Carga la blockchain desde JSON.
        Reconstruye el UTXOSet por separado y lo enlaza.
        Retorna None si no existe estado guardado.
        """
        if not self.state_exists():
            return None

        with open(self._path(self.UTXOS_FILE), "r") as f:
            utxo_data = json.load(f)
        utxo_set = UTXOSet.from_dict(utxo_data)

        with open(self._path(self.BLOCKCHAIN_FILE), "r") as f:
            blockchain_data = json.load(f)
        blockchain = Blockchain.from_dict(blockchain_data, utxo_set)

        return blockchain

    def save_wallets(self, wallets: List[Wallet]) -> None:
        """
        Persiste las wallets incluyendo clave privada.
        Este archivo debe tratarse como secreto en producción.
        """
        data = [w.to_dict(include_private=True) for w in wallets]
        with open(self._path(self.WALLETS_FILE), "w") as f:
            json.dump(data, f, indent=2)

    def load_wallets(self) -> List[Wallet]:
        """
        Carga wallets desde JSON.
        Retorna lista vacía si no existe el archivo.
        """
        path = self._path(self.WALLETS_FILE)
        if not path.exists():
            return []

        with open(path, "r") as f:
            data = json.load(f)
        return [Wallet.from_dict(w) for w in data]

    def delete_state(self) -> None:
        """Elimina todos los archivos de estado. Útil para tests y reset."""
        for filename in [self.BLOCKCHAIN_FILE, self.UTXOS_FILE, self.WALLETS_FILE]:
            path = self._path(filename)
            if path.exists():
                path.unlink()
    
    def save_mempool(self, mempool: Mempool) -> None:
        with open(self._path(self.MEMPOOL_FILE), "w") as f:
            import json
            json.dump(mempool.to_dict(), f, indent=2)

    def load_mempool(self) -> Mempool:
        path = self._path(self.MEMPOOL_FILE)
        if not path.exists():
            return Mempool()
        with open(path, "r") as f:
            import json
            data = json.load(f)
        return Mempool.from_dict(data)