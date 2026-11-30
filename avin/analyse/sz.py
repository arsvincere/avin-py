# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from enum import IntEnum
from typing import override


class Sz(IntEnum):
    XS = -2
    S = -1
    M = 0
    L = 1
    XL = 2

    @override
    def __str__(self) -> str:
        return _SZ_NAMES[self]

    @property
    def range(self) -> tuple[float, float]:
        return _SZ_RANGES[self]

    @classmethod
    def from_cdf(cls, value: float) -> Sz:
        return cls.from_percent(value * 100)

    @classmethod
    def from_percent(cls, pct: float) -> Sz:
        if pct < 0.0 or pct > 100.0:
            raise ValueError(f"Invalid percent value: {pct}")

        for threshold, sz in _SZ_THRESHOLDS:
            if pct < threshold:
                return sz

        return cls.XL


_SZ_RANGES: dict[Sz, tuple[float, float]] = {
    Sz.XS: (0.0, 10.0),
    Sz.S: (10.0, 30.0),
    Sz.M: (30.0, 70.0),
    Sz.L: (70.0, 90.0),
    Sz.XL: (90.0, 100.0),
}

_SZ_THRESHOLDS: tuple[tuple[float, Sz], ...] = (
    (10.0, Sz.XS),
    (30.0, Sz.S),
    (70.0, Sz.M),
    (90.0, Sz.L),
    (100.0, Sz.XL),
)

_SZ_NAMES: dict[Sz, str] = {
    Sz.XS: "XS",
    Sz.S: "S",
    Sz.M: "M",
    Sz.L: "L",
    Sz.XL: "XL",
}
