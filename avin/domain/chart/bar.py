# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime as DateTime

from avin.domain.chart.bar_kind import BarKind
from avin.domain.price import Price
from avin.domain.price_range import PriceRange
from avin.domain.time import Time


@dataclass(frozen=True, slots=True)
class Bar:
    t: Time
    o: float
    h: float
    l: float  # noqa: E741
    c: float
    v: float

    def __post_init__(self) -> None:
        if not isinstance(self.t, Time):
            raise TypeError(f"Expected Time, got {type(self.t).__name__}")

        for name, val in (
            ("o", self.o),
            ("h", self.h),
            ("l", self.l),
            ("c", self.c),
            ("v", self.v),
        ):
            if not isinstance(val, (int, float)) or isinstance(val, bool):
                raise TypeError(
                    f"Expected float for '{name}', got {type(val).__name__}"
                )
            if not math.isfinite(val):
                raise ValueError(f"Bar '{name}' must be finite, got {val!r}")

        if not self.l <= self.o <= self.h:
            raise ValueError("Bar open is outside range")

        if not self.l <= self.c <= self.h:
            raise ValueError("Bar close is outside range")

        if self.v < 0:
            raise ValueError("Bar volume is negative")

    def __str__(self) -> str:
        return f"Bar {self.t} {self.o} {self.h} {self.l} {self.c} {self.v}"

    def __contains__(self, price: float) -> bool:
        return self.l <= price <= self.h

    @property
    def dt(self) -> DateTime:
        return self.t.dt()

    @property
    def kind(self) -> BarKind:
        if self.is_bull():
            return BarKind.BULL

        if self.is_bear():
            return BarKind.BEAR

        return BarKind.NEUTRAL

    def is_bull(self) -> bool:
        return self.o < self.c

    def is_bear(self) -> bool:
        return self.o > self.c

    def is_neutral(self) -> bool:
        return self.o == self.c

    def range(self) -> PriceRange:
        low = Price.from_float(self.l)
        high = Price.from_float(self.h)
        return PriceRange(low, high)

    def body(self) -> PriceRange:
        low = Price.from_float(min(self.o, self.c))
        high = Price.from_float(max(self.o, self.c))
        return PriceRange(low, high)

    def lower(self) -> PriceRange:
        low = Price.from_float(self.l)
        high = Price.from_float(min(self.o, self.c))
        return PriceRange(low, high)

    def upper(self) -> PriceRange:
        low = Price.from_float(max(self.o, self.c))
        high = Price.from_float(self.h)
        return PriceRange(low, high)

    @classmethod
    def join(cls, b1: Bar, b2: Bar) -> Bar:
        if not isinstance(b1, Bar) or not isinstance(b2, Bar):
            raise TypeError("Expected Bar instances")

        if b1.t > b2.t:
            raise ValueError(
                f"Cannot join bars in reverse order: {b1.t} > {b2.t}"
            )

        return cls(
            t=b1.t,
            o=b1.o,
            h=max(b1.h, b2.h),
            l=min(b1.l, b2.l),
            c=b2.c,
            v=b1.v + b2.v,
        )
