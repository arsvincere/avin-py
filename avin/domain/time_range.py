# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from avin.domain.time import Time

if TYPE_CHECKING:
    from avin.domain.year import Year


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

    def years(self) -> list[Year]:
        from avin.domain.year import Year

        if self.is_empty():
            return []

        first_year = Year.from_time(self.begin).value
        last_year = Year.from_time(Time(self.end.ts - 1)).value

        return [Year(y) for y in range(first_year, last_year + 1)]
