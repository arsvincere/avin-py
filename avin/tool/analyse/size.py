# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from bisect import bisect_right
from enum import IntEnum
from typing import override

import msgspec
import polars as pl
from avin.tool.analyse.sz import Sz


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
        if value < 0.0 or value > 1.0:
            raise ValueError(f"Invalid CDF value: {value}")

        for threshold, size in _SIZE_THRESHOLDS:
            if value < threshold:
                return size

        return cls.GREATEST_BIG


class SizeBins(msgspec.Struct, frozen=True):
    sizes: tuple[Size, ...]
    begins: tuple[float, ...]
    ends: tuple[float, ...]

    def of(self, value: float) -> Size:
        idx = bisect_right(self.ends, value)
        if idx >= len(self.sizes):
            return Size.GREATEST_BIG
        return self.sizes[idx]

    @classmethod
    def from_df(cls, df: pl.DataFrame) -> SizeBins:
        return cls(
            sizes=tuple(Size(v) for v in df["size"].to_list()),
            begins=tuple(df["begin"].to_list()),
            ends=tuple(df["end"].to_list()),
        )

    @staticmethod
    def eval(dist_df: pl.DataFrame) -> pl.DataFrame:
        vals = dist_df["val"].to_list()
        cdfs = dist_df["cdf"].to_list()

        sizes: list[int] = []
        begins: list[float] = []
        ends: list[float] = []

        b = float(vals[0])
        for size in Size:
            _, max_cdf = size.range
            idx = bisect_right(cdfs, max_cdf) - 1
            e = b if idx < 0 else float(vals[idx])
            sizes.append(size.value)
            begins.append(b)
            ends.append(e)
            b = e

        return pl.DataFrame(
            {
                "size": pl.Series(sizes, dtype=pl.Int8),
                "begin": pl.Series(begins, dtype=pl.Float64),
                "end": pl.Series(ends, dtype=pl.Float64),
            }
        )


_SIZE_RANGES: dict[Size, tuple[float, float]] = {
    Size.GREATEST_SMALL: (0.00, 0.01),
    Size.ANOMAL_SMALL: (0.01, 0.03),
    Size.EXTRA_SMALL: (0.03, 0.05),
    Size.VERY_SMALL: (0.05, 0.10),
    Size.SMALLEST: (0.10, 0.20),
    Size.SMALLER: (0.20, 0.30),
    Size.SMALL: (0.30, 0.40),
    Size.MID: (0.40, 0.60),
    Size.BIG: (0.60, 0.70),
    Size.BIGGER: (0.70, 0.80),
    Size.BIGGEST: (0.80, 0.90),
    Size.VERY_BIG: (0.90, 0.95),
    Size.EXTRA_BIG: (0.95, 0.97),
    Size.ANOMAL_BIG: (0.97, 0.99),
    Size.GREATEST_BIG: (0.99, 1.00),
}

_SIZE_THRESHOLDS: tuple[tuple[float, Size], ...] = (
    (0.01, Size.GREATEST_SMALL),
    (0.03, Size.ANOMAL_SMALL),
    (0.05, Size.EXTRA_SMALL),
    (0.10, Size.VERY_SMALL),
    (0.20, Size.SMALLEST),
    (0.30, Size.SMALLER),
    (0.40, Size.SMALL),
    (0.60, Size.MID),
    (0.70, Size.BIG),
    (0.80, Size.BIGGER),
    (0.90, Size.BIGGEST),
    (0.95, Size.VERY_BIG),
    (0.97, Size.EXTRA_BIG),
    (0.99, Size.ANOMAL_BIG),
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
