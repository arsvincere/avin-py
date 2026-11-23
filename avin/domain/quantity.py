# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True, slots=True, order=True)
class Quantity:
    value: float

    def __post_init__(self) -> None:
        if not isinstance(self.value, int | float) or isinstance(
            self.value, bool
        ):
            raise TypeError(
                f"Expected float or int, got {type(self.value).__name__}"
            )

        val = float(self.value)
        if not math.isfinite(val):
            raise ValueError(f"Quantity must be finite, got {self.value!r}")

        if val < 0:
            raise ValueError(
                f"Quantity cannot be negative, got {self.value!r}"
            )

        object.__setattr__(self, "value", val)

    def __str__(self) -> str:
        return format(Decimal(str(self.value)), "f")
