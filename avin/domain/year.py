# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC
from datetime import datetime as DateTime

from avin.domain.time import Time
from avin.domain.time_range import TimeRange

_MIN_YEAR = 1970
_MAX_YEAR = 9998


@dataclass(frozen=True, slots=True, order=True)
class Year:
    value: int

    def __post_init__(self) -> None:
        if not isinstance(self.value, int) or isinstance(self.value, bool):
            raise TypeError(f"Expected int, got {type(self.value).__name__}")

        if not _MIN_YEAR <= self.value <= _MAX_YEAR:
            raise ValueError(
                f"Year must be in {_MIN_YEAR}..{_MAX_YEAR}, got {self.value}"
            )

    def __str__(self) -> str:
        return str(self.value)

    def key(self) -> str:
        return str(self.value)

    def time_range(self) -> TimeRange:
        begin = Time.from_dt(DateTime(self.value, 1, 1, tzinfo=UTC))
        end = Time.from_dt(DateTime(self.value + 1, 1, 1, tzinfo=UTC))
        return TimeRange(begin, end)

    @classmethod
    def from_key(cls, key: str) -> Year:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip()
        if not normalized.isdigit():
            raise ValueError(f"Invalid year key '{key}'")

        return cls(int(normalized))

    @classmethod
    def from_time(cls, time: Time) -> Year:
        if not isinstance(time, Time):
            raise TypeError(f"Expected Time, got {type(time).__name__}")

        return cls(time.dt().year)
