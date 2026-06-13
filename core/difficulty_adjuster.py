from __future__ import annotations
import time
from typing import Optional


class DifficultyAdjuster:
    """
    Ajusta la dificultad del PoW dinámicamente para mantener
    un tiempo de minado estable entre bloques.

    Lógica:
        Cada ADJUSTMENT_INTERVAL bloques, mide cuánto tardaron
        en minarse. Si tardaron menos de lo esperado, sube la
        dificultad. Si tardaron más, la baja.

    Fórmula (igual que Bitcoin):
        nueva_dificultad = dificultad_actual * (tiempo_real / tiempo_objetivo)
        — acotada entre [MIN_DIFFICULTY, MAX_DIFFICULTY]
        — con factor de amortiguación para evitar oscilaciones bruscas
    """

    ADJUSTMENT_INTERVAL: int = 5
    TARGET_TIME_SECONDS: float = 30.0
    MIN_DIFFICULTY: int = 1
    MAX_DIFFICULTY: int = 8
    DAMPING_FACTOR: float = 2.0   # máximo cambio permitido por ajuste

    @classmethod
    def should_adjust(cls, blockchain) -> bool:
        """
        Retorna True si la altura actual es múltiplo del intervalo
        y hay suficientes bloques para medir.
        """
        height = blockchain.height
        return (
            height >= cls.ADJUSTMENT_INTERVAL
            and height % cls.ADJUSTMENT_INTERVAL == 0
        )

    @classmethod
    def calculate_new_difficulty(cls, blockchain) -> int:
        """
        Calcula la nueva dificultad basándose en el tiempo real
        de los últimos ADJUSTMENT_INTERVAL bloques.
        """
        chain = blockchain.chain
        interval = cls.ADJUSTMENT_INTERVAL

        last_block = chain[-1]
        first_block = chain[-interval]

        time_taken = last_block.header.timestamp - first_block.header.timestamp
        time_taken = max(time_taken, 1.0)   # evitar división por cero

        target_total = cls.TARGET_TIME_SECONDS * interval
        current_difficulty = blockchain.difficulty

        ratio = time_taken / target_total

        ratio = max(ratio, 1.0 / cls.DAMPING_FACTOR)
        ratio = min(ratio, cls.DAMPING_FACTOR)

        new_difficulty = round(current_difficulty / ratio)
        new_difficulty = max(cls.MIN_DIFFICULTY, min(cls.MAX_DIFFICULTY, new_difficulty))

        return new_difficulty

    @classmethod
    def apply_if_needed(cls, blockchain) -> Optional[int]:
        """
        Aplica el ajuste de dificultad si corresponde.
        Retorna la nueva dificultad si hubo ajuste, None si no.
        Modifica blockchain.difficulty directamente.
        """
        if not cls.should_adjust(blockchain):
            return None

        new_difficulty = cls.calculate_new_difficulty(blockchain)
        old_difficulty = blockchain.difficulty
        blockchain.difficulty = new_difficulty

        return new_difficulty if new_difficulty != old_difficulty else None

    @classmethod
    def get_adjustment_info(cls, blockchain) -> dict:
        """
        Retorna información sobre el estado del ajuste.
        Útil para mostrar en la UI.
        """
        chain = blockchain.chain
        height = blockchain.height
        interval = cls.ADJUSTMENT_INTERVAL

        blocks_until_adjustment = interval - (height % interval)
        if blocks_until_adjustment == interval:
            blocks_until_adjustment = 0

        info = {
            "current_difficulty": blockchain.difficulty,
            "blocks_until_adjustment": blocks_until_adjustment,
            "adjustment_interval": interval,
            "target_seconds_per_block": cls.TARGET_TIME_SECONDS,
        }

        if height >= 2:
            recent = chain[-min(5, height):]
            times = [
                recent[i].header.timestamp - recent[i-1].header.timestamp
                for i in range(1, len(recent))
            ]
            info["avg_block_time_seconds"] = sum(times) / len(times) if times else 0.0

        return info