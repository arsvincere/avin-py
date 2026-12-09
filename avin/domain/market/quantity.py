# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from decimal import Decimal

import msgspec
from avin.core.math import is_zero


class Quantity(msgspec.Struct, frozen=True, order=True):
    value: float

    def __post_init__(self) -> None:
        val = float(self.value)
        if not math.isfinite(val):
            raise ValueError(f"Quantity must be finite, got {self.value!r}")

        if val < 0:
            raise ValueError(
                f"Quantity cannot be negative, got {self.value!r}"
            )

        self.__setattr__("value", val)

    def __str__(self) -> str:
        return format(Decimal(str(self.value)), "f")

    @property
    def is_zero(self) -> bool:
        return is_zero(self.value)
