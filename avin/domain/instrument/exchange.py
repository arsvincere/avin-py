# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum

from avin.domain.data.provider import Provider


class Exchange(enum.Enum):
    BYBIT = "Bybit"
    MOEX = "MOEX"

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.name.lower()

    def provider(self) -> Provider | None:
        match self:
            case Exchange.BYBIT:
                return Provider.BYBIT
            case Exchange.MOEX:
                return None

    @classmethod
    def from_key(cls, key: str) -> Exchange:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown exchange '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
