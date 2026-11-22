# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.time import Time


@dataclass(frozen=True, slots=True)
class TimeRange:
    begin: Time
    end: Time

    def __post_init__(self) -> None:
        if not isinstance(self.begin, Time):
            raise TypeError(f"Expected Time, got {type(self.begin).__name__}")

        if not isinstance(self.end, Time):
            raise TypeError(f"Expected Time, got {type(self.end).__name__}")

        if self.begin > self.end:
            raise ValueError(
                f"TimeRange begin > end [{self.begin}, {self.end})"
            )

    def __str__(self) -> str:
        return f"[{self.begin}, {self.end})"

    def __contains__(self, value: Time) -> bool:
        if not isinstance(value, Time):
            raise TypeError(f"Expected Time, got {type(value).__name__}")

        return self.begin <= value < self.end

    def is_empty(self) -> bool:
        return self.begin == self.end
