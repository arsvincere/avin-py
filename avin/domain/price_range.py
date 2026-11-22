# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from avin.domain.price import Price


@dataclass(frozen=True, slots=True)
class PriceRange:
    low: Price
    high: Price

    def __post_init__(self) -> None:
        if not isinstance(self.low, Price):
            raise TypeError(f"Expected Price, got {type(self.low).__name__}")

        if not isinstance(self.high, Price):
            raise TypeError(f"Expected Price, got {type(self.high).__name__}")

        if self.low.value > self.high.value:
            raise ValueError(
                f"PriceRange low > high [{self.low}, {self.high}]"
            )

    def __str__(self) -> str:
        return f"[{self.low}, {self.high}]"

    def __contains__(self, p: Price) -> bool:
        if not isinstance(p, Price):
            raise TypeError(f"Expected Price, got {type(p).__name__}")

        return self.low <= p <= self.high

    def width(self) -> Decimal:
        return self.high.value - self.low.value
