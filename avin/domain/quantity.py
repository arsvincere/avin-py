# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True, slots=True, order=True)
class Quantity:
    value: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.value, Decimal):
            raise TypeError(
                f"Expected Decimal, got {type(self.value).__name__}"
            )

        if not self.value.is_finite():
            raise ValueError(f"Quantity must be finite, got {self.value!r}")

        if self.value < 0:
            raise ValueError(
                f"Quantity cannot be negative, got {self.value!r}"
            )

    def __str__(self) -> str:
        return format(self.value, "f")

    @classmethod
    def from_str(cls, s: str) -> Quantity:
        if not isinstance(s, str):
            raise TypeError(f"Expected str, got {type(s).__name__}")

        try:
            return cls(Decimal(s.strip()))
        except InvalidOperation as e:
            raise ValueError(f"Invalid quantity string '{s}'") from e

    @classmethod
    def from_float(cls, value: float | int) -> Quantity:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeError(
                f"Expected float or int, got {type(value).__name__}"
            )

        return cls(Decimal(str(value)))
