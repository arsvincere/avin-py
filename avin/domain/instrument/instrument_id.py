# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.ticker import Ticker


@dataclass(frozen=True, slots=True)
class InstrumentId:
    exchange: Exchange
    category: Category
    ticker: Ticker

    def __post_init__(self) -> None:
        if not isinstance(self.exchange, Exchange):
            raise TypeError(
                f"Expected Exchange, got {type(self.exchange).__name__}"
            )

        if not isinstance(self.category, Category):
            raise TypeError(
                f"Expected Category, got {type(self.category).__name__}"
            )

        if not isinstance(self.ticker, Ticker):
            raise TypeError(
                f"Expected Ticker, got {type(self.ticker).__name__}"
            )

    def __str__(self) -> str:
        e = self.exchange.key().upper()
        c = self.category.key().upper()
        t = self.ticker

        return f"{e}.{c}.{t}"

    @classmethod
    def parse(cls, value: str) -> InstrumentId:
        if not isinstance(value, str):
            raise TypeError(f"Expected str, got {type(value).__name__}")

        parts = value.strip().split(".", maxsplit=2)
        if len(parts) != 3:
            raise ValueError(
                f"Invalid InstrumentId '{value}'. "
                "Expected format: '<EXCHANGE>.<CATEGORY>.<TICKER>'"
            )

        e = Exchange.from_key(parts[0])
        c = Category.from_key(parts[1])
        t = Ticker.from_key(parts[2])

        return cls(e, c, t)
