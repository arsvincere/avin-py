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


class Sz(IntEnum):
    XS = -2
    S = -1
    M = 0
    L = 1
    XL = 2

    @override
    def __str__(self) -> str:
        return self.name

    @property
    def range(self) -> tuple[float, float]:
        return _SZ_RANGES[self]

    @classmethod
    def from_cdf(cls, value: float) -> Sz:
        if value < 0.0 or value > 1.0:
            raise ValueError(f"Invalid CDF value: {value}")

        for threshold, sz in _SZ_THRESHOLDS:
            if value < threshold:
                return sz

        return cls.XL


class SzBins(msgspec.Struct, frozen=True):
    szs: tuple[Sz, ...]
    begins: tuple[float, ...]
    ends: tuple[float, ...]

    def of(self, value: float) -> Sz:
        idx = bisect_right(self.ends, value)
        if idx >= len(self.szs):
            return Sz.XL
        return self.szs[idx]

    @classmethod
    def from_df(cls, df: pl.DataFrame) -> SzBins:
        return cls(
            szs=tuple(Sz(v) for v in df["sz"].to_list()),
            begins=tuple(df["begin"].to_list()),
            ends=tuple(df["end"].to_list()),
        )

    @staticmethod
    def eval(dist_df: pl.DataFrame) -> pl.DataFrame:
        vals = dist_df["val"].to_list()
        cdfs = dist_df["cdf"].to_list()

        szs: list[int] = []
        begins: list[float] = []
        ends: list[float] = []

        b = float(vals[0])
        for sz in Sz:
            _, max_cdf = sz.range
            idx = bisect_right(cdfs, max_cdf) - 1
            e = b if idx < 0 else float(vals[idx])
            szs.append(sz.value)
            begins.append(b)
            ends.append(e)
            b = e

        return pl.DataFrame(
            {
                "sz": pl.Series(szs, dtype=pl.Int8),
                "begin": pl.Series(begins, dtype=pl.Float64),
                "end": pl.Series(ends, dtype=pl.Float64),
            }
        )


_SZ_RANGES: dict[Sz, tuple[float, float]] = {
    Sz.XS: (0.0, 0.10),
    Sz.S: (0.10, 0.30),
    Sz.M: (0.30, 0.70),
    Sz.L: (0.70, 0.90),
    Sz.XL: (0.90, 1.00),
}

_SZ_THRESHOLDS: tuple[tuple[float, Sz], ...] = (
    (0.10, Sz.XS),
    (0.30, Sz.S),
    (0.70, Sz.M),
    (0.90, Sz.L),
)
