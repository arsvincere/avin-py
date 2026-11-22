# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class MarketData(enum.Enum):
    BAR_1M = "Bar 1M"
    BAR_5M = "Bar 5M"
    BAR_10M = "Bar 10M"
    BAR_15M = "Bar 15M"
    BAR_1H = "Bar 1H"
    BAR_4H = "Bar 4H"
    BAR_DAY = "Bar D"
    BAR_WEEK = "Bar W"
    BAR_MONTH = "Bar M"

    TICK = "Tick"
    BOOK = "Book"
    TRADE_STATS = "Trade Stats"
    ORDER_STATS = "Order Stats"
    OB_STATS = "OB Stats"

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> MarketData:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown MarketData '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
