# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime as DateTime

_EPOCH = DateTime(1970, 1, 1, tzinfo=UTC)
_NANOS_PER_SECOND = 1_000_000_000
_NANOS_PER_MICROSECOND = 1_000
_SECONDS_PER_DAY = 86_400
_STR_FORMATS = (
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)


@dataclass(frozen=True, slots=True, order=True)
class Time:
    ts: int

    def __post_init__(self) -> None:
        if not isinstance(self.ts, int) or isinstance(self.ts, bool):
            raise TypeError(f"Expected int, got {type(self.ts).__name__}")

    def __str__(self) -> str:
        dt = self.dt()

        if dt.microsecond:
            return dt.strftime("%Y-%m-%d %H:%M:%S.%f")
        if dt.second:
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        if dt.hour or dt.minute:
            return dt.strftime("%Y-%m-%d %H:%M")

        return dt.strftime("%Y-%m-%d")

    def dt(self) -> DateTime:
        seconds, nanos = divmod(self.ts, _NANOS_PER_SECOND)

        return DateTime.fromtimestamp(seconds, tz=UTC).replace(
            microsecond=nanos // _NANOS_PER_MICROSECOND
        )

    @classmethod
    def now(cls) -> Time:
        return cls(time.time_ns())

    @classmethod
    def from_str(cls, s: str) -> Time:
        if not isinstance(s, str):
            raise TypeError(f"Expected str, got {type(s).__name__}")

        normalized = s.strip()
        for fmt in _STR_FORMATS:
            try:
                dt = DateTime.strptime(normalized, fmt).replace(tzinfo=UTC)
                return cls.from_dt(dt)
            except ValueError:
                continue

        raise ValueError(
            f"Invalid time string '{s}'. "
            "Expected formats: YYYY-MM-DD HH:MM:SS.ffffff, "
            "YYYY-MM-DD HH:MM:SS, YYYY-MM-DD HH:MM, or YYYY-MM-DD"
        )

    @classmethod
    def from_dt(cls, dt: DateTime) -> Time:
        if not isinstance(dt, DateTime):
            raise TypeError(f"Expected datetime, got {type(dt).__name__}")

        if dt.tzinfo != UTC:
            raise ValueError(f"Expected UTC datetime, got {dt.tzinfo}")

        delta = dt - _EPOCH
        seconds = delta.days * _SECONDS_PER_DAY + delta.seconds
        ts = (
            seconds * _NANOS_PER_SECOND
            + delta.microseconds * _NANOS_PER_MICROSECOND
        )

        return cls(ts)
