# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class Category(enum.Enum):
    INDEX = "Index"
    SHARE = "Share"
    FUTURE = "Future"
    BOND = "Bond"
    OPTION = "Option"
    ETF = "ETF"
    CURRENCY = "Currency"

    CRYPTO = "Crypto"
    PERPETUAL = "Perpetual"

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> Category:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown category '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
