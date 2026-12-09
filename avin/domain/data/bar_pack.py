# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math
from bisect import bisect_left
from collections.abc import Iterable, Iterator, Sequence

from avin.domain.chart.bar import Bar
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year


class BarPack:
    def __init__(
        self,
        instrument: InstrumentInfo,
        tf: TimeFrame,
        time_range: TimeRange,
        bars: Iterable[Bar],
    ) -> None:
        if time_range.is_empty:
            raise ValueError("BarPack time_range cannot be empty")

        if not time_range.is_single_year:
            raise ValueError(
                "BarPack time_range cannot span multiple years: "
                f"{time_range.to_years()}"
            )

        items: list[Bar] = []
        for bar in bars:
            _check_ohlcv(bar)
            if items:
                prev_t = items[-1].t
                if bar.t < prev_t:
                    raise ValueError("Bars must be sorted by time")
                if bar.t == prev_t:
                    raise ValueError("Bars contain duplicate times")

            if bar.t not in time_range:
                raise ValueError(
                    f"Bar time {bar.t} is outside pack range {time_range}"
                )

            if tf.begin_frame(bar.t) != bar.t:
                raise ValueError(
                    f"Bar time {bar.t} is not aligned to timeframe {tf}"
                )

            items.append(bar)

        self._instrument = instrument
        self._tf = tf
        self._range = time_range
        self._bars = items

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self) -> Iterator[Bar]:
        return iter(self._bars)

    def __str__(self) -> str:
        return (
            f"BarPack({self._instrument.iid}, {self._tf}, "
            f"{self._range}, len={len(self._bars)})"
        )

    @property
    def instrument(self) -> InstrumentInfo:
        return self._instrument

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def time_range(self) -> TimeRange:
        return self._range

    @property
    def year(self) -> Year:
        return Year.from_time(self._range.begin)

    @property
    def bars(self) -> list[Bar]:
        return list(self._bars)

    @property
    def is_empty(self) -> bool:
        return not self._bars

    @classmethod
    def from_bars(
        cls,
        instrument: InstrumentInfo,
        tf: TimeFrame,
        bars: Sequence[Bar],
    ) -> list[BarPack]:
        if not bars:
            return []

        full_range = TimeRange(bars[0].t, tf.end_frame(bars[-1].t))
        packs: list[BarPack] = []

        for year in full_range.to_years():
            left = bisect_left(bars, year.begin, key=lambda b: b.t)
            right = bisect_left(bars, year.end, key=lambda b: b.t)
            year_bars = bars[left:right]
            if not year_bars:
                continue

            tr = TimeRange(year_bars[0].t, tf.end_frame(year_bars[-1].t))
            packs.append(cls(instrument, tf, tr, year_bars))

        return packs


def _check_ohlcv(bar: Bar) -> None:
    for name, value in (
        ("open", bar.o),
        ("high", bar.h),
        ("low", bar.l),
        ("close", bar.c),
        ("volume", bar.v),
    ):
        if not math.isfinite(value):
            raise ValueError(f"Bar '{name}' must be finite, got {value!r}")

    if not bar.l <= bar.o <= bar.h:
        raise ValueError("Bar open is outside range")

    if not bar.l <= bar.c <= bar.h:
        raise ValueError("Bar close is outside range")

    if bar.v < 0:
        raise ValueError("Bar volume is negative")
