# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from enum import IntEnum
from typing import override

from avin.analyse.sz import Sz


class Size(IntEnum):
    GREATEST_SMALL = -7
    ANOMAL_SMALL = -6
    EXTRA_SMALL = -5
    VERY_SMALL = -4
    SMALLEST = -3
    SMALLER = -2
    SMALL = -1
    MID = 0
    BIG = 1
    BIGGER = 2
    BIGGEST = 3
    VERY_BIG = 4
    EXTRA_BIG = 5
    ANOMAL_BIG = 6
    GREATEST_BIG = 7

    @override
    def __str__(self) -> str:
        return _SIZE_NAMES[self]

    @property
    def range(self) -> tuple[float, float]:
        return _SIZE_RANGES[self]

    @property
    def sz(self) -> Sz:
        return _SIZE_TO_SZ[self]

    @classmethod
    def from_cdf(cls, value: float) -> Size:
        return cls.from_percent(value * 100)

    @classmethod
    def from_percent(cls, pct: float) -> Size:
        if pct < 0.0 or pct > 100.0:
            raise ValueError(f"Invalid percent value: {pct}")

        for threshold, size in _SIZE_THRESHOLDS:
            if pct < threshold:
                return size

        return cls.GREATEST_BIG


_SIZE_RANGES: dict[Size, tuple[float, float]] = {
    Size.GREATEST_SMALL: (0.0, 1.0),
    Size.ANOMAL_SMALL: (1.0, 3.0),
    Size.EXTRA_SMALL: (3.0, 5.0),
    Size.VERY_SMALL: (5.0, 10.0),
    Size.SMALLEST: (10.0, 20.0),
    Size.SMALLER: (20.0, 30.0),
    Size.SMALL: (30.0, 40.0),
    Size.MID: (40.0, 60.0),
    Size.BIG: (60.0, 70.0),
    Size.BIGGER: (70.0, 80.0),
    Size.BIGGEST: (80.0, 90.0),
    Size.VERY_BIG: (90.0, 95.0),
    Size.EXTRA_BIG: (95.0, 97.0),
    Size.ANOMAL_BIG: (97.0, 99.0),
    Size.GREATEST_BIG: (99.0, 100.0),
}

_SIZE_THRESHOLDS: tuple[tuple[float, Size], ...] = (
    (1.0, Size.GREATEST_SMALL),
    (3.0, Size.ANOMAL_SMALL),
    (5.0, Size.EXTRA_SMALL),
    (10.0, Size.VERY_SMALL),
    (20.0, Size.SMALLEST),
    (30.0, Size.SMALLER),
    (40.0, Size.SMALL),
    (60.0, Size.MID),
    (70.0, Size.BIG),
    (80.0, Size.BIGGER),
    (90.0, Size.BIGGEST),
    (95.0, Size.VERY_BIG),
    (97.0, Size.EXTRA_BIG),
    (99.0, Size.ANOMAL_BIG),
    (100.0, Size.GREATEST_BIG),
)

_SIZE_NAMES: dict[Size, str] = {
    Size.GREATEST_SMALL: "Greatest Small",
    Size.ANOMAL_SMALL: "Anomal Small",
    Size.EXTRA_SMALL: "Extra Small",
    Size.VERY_SMALL: "Very Small",
    Size.SMALLEST: "Smallest",
    Size.SMALLER: "Smaller",
    Size.SMALL: "Small",
    Size.MID: "Mid",
    Size.BIG: "Big",
    Size.BIGGER: "Bigger",
    Size.BIGGEST: "Biggest",
    Size.VERY_BIG: "Very Big",
    Size.EXTRA_BIG: "Extra Big",
    Size.ANOMAL_BIG: "Anomal Big",
    Size.GREATEST_BIG: "Greatest Big",
}

_SIZE_TO_SZ: dict[Size, Sz] = {
    Size.GREATEST_SMALL: Sz.XS,
    Size.ANOMAL_SMALL: Sz.XS,
    Size.EXTRA_SMALL: Sz.XS,
    Size.VERY_SMALL: Sz.XS,
    Size.SMALLEST: Sz.S,
    Size.SMALLER: Sz.S,
    Size.SMALL: Sz.M,
    Size.MID: Sz.M,
    Size.BIG: Sz.M,
    Size.BIGGER: Sz.L,
    Size.BIGGEST: Sz.L,
    Size.VERY_BIG: Sz.XL,
    Size.EXTRA_BIG: Sz.XL,
    Size.ANOMAL_BIG: Sz.XL,
    Size.GREATEST_BIG: Sz.XL,
}
