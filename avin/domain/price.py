# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from dataclasses import dataclass

from avin.fmt import format_float


@dataclass(frozen=True, slots=True, order=True)
class Price:
    value: float

    def __post_init__(self) -> None:
        val = float(self.value)
        if not math.isfinite(val):
            raise ValueError(f"Price must be finite, got {self.value!r}")

        object.__setattr__(self, "value", val)

    def __str__(self) -> str:
        return format_float(self.value)
