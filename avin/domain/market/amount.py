# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math

import msgspec
from avin.core.fmt import format_float
from avin.core.math import is_zero


class Amount(msgspec.Struct, frozen=True, order=True):
    value: float

    def __post_init__(self) -> None:
        val = float(self.value)
        if not math.isfinite(val):
            raise ValueError(f"Amount must be finite, got {self.value!r}")

        self.__setattr__("value", val)

    def __str__(self) -> str:
        return format_float(self.value)

    @property
    def is_zero(self) -> bool:
        return is_zero(self.value)
