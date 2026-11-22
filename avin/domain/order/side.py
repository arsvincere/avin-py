# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class Side(enum.Enum):
    BUY = "Buy"
    SELL = "Sell"

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.name.lower()

    def opposite(self) -> Side:
        return Side.SELL if self is Side.BUY else Side.BUY

    @classmethod
    def from_key(cls, key: str) -> Side:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip().lower()
        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown side '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
