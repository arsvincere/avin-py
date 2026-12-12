# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Iterator, Sequence

from avin.domain.footprint.tick import Tick
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time import DAY, Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame


class TickPack:
    def __init__(
        self,
        instrument: InstrumentInfo,
        time_range: TimeRange,
        ticks: Sequence[Tick],
    ) -> None:
        if time_range.is_empty:
            raise ValueError("TickPack time_range cannot be empty")

        if not time_range.is_single_day:
            raise ValueError(
                f"TickPack time_range cannot span multiple days: {time_range}"
            )

        items: list[Tick] = []
        for tick in ticks:
            _check_tick(tick)
            if items and tick.time < items[-1].time:
                raise ValueError("Ticks must be sorted by time")

            if tick.time not in time_range:
                raise ValueError(
                    f"Tick {tick} is outside pack range {time_range}"
                )

            items.append(tick)

        self._instrument = instrument
        self._range = time_range
        self._ticks = items

    def __len__(self) -> int:
        return len(self._ticks)

    def __iter__(self) -> Iterator[Tick]:
        return iter(self._ticks)

    def __str__(self) -> str:
        return (
            f"TickPack({self._instrument.iid}, "
            f"{self._range}, len={len(self._ticks)})"
        )

    @property
    def instrument(self) -> InstrumentInfo:
        return self._instrument

    @property
    def time_range(self) -> TimeRange:
        return self._range

    @property
    def day(self) -> Time:
        return TimeFrame.DAY.begin_frame(self._range.begin)

    @property
    def ticks(self) -> list[Tick]:
        return list(self._ticks)

    @property
    def is_empty(self) -> bool:
        return not self._ticks

    @classmethod
    def from_ticks(
        cls,
        instrument: InstrumentInfo,
        ticks: Sequence[Tick],
    ) -> list[TickPack]:
        if not ticks:
            return []

        packs: list[TickPack] = []
        day_begin = TimeFrame.DAY.begin_frame(ticks[0].time)
        last_time = ticks[-1].time

        while day_begin <= last_time:
            day_end = Time(day_begin.ts + DAY)
            left = bisect_left(ticks, day_begin, key=lambda t: t.time)
            right = bisect_left(ticks, day_end, key=lambda t: t.time)
            day_ticks = ticks[left:right]

            if day_ticks:
                tr = TimeRange(day_begin, day_end)
                packs.append(cls(instrument, tr, day_ticks))

            day_begin = day_end

        return packs


def _check_tick(tick: Tick) -> None:
    for name, value in (
        ("price", tick.price),
        ("qty", tick.qty),
        ("amount", tick.amount),
    ):
        if not math.isfinite(value):
            raise ValueError(f"Tick '{name}' must be finite, got {value!r}")

    if tick.qty < 0:
        raise ValueError(f"Tick qty cannot be negative, got {tick.qty!r}")

    if tick.amount < 0:
        raise ValueError(
            f"Tick amount cannot be negative, got {tick.amount!r}"
        )
