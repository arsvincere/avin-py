# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable, Iterator

from avin.domain.chart.bar import Bar
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year


class BarPack:
    def __init__(
        self,
        instrument: InstrumentInfo,
        tf: TimeFrame,
        time_range: TimeRange,
        bars: Iterable[Bar],
    ) -> None:
        if not isinstance(instrument, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, got {type(instrument).__name__}"
            )

        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        if not isinstance(time_range, TimeRange):
            raise TypeError(
                f"Expected TimeRange, got {type(time_range).__name__}"
            )

        if time_range.is_empty():
            raise ValueError("BarPack time_range cannot be empty")

        begin_year = Year.from_time(time_range.begin)
        end_year = Year.from_time(Time(time_range.end.ts - 1))
        if begin_year != end_year:
            raise ValueError(
                "BarPack time_range cannot span multiple years: "
                f"{begin_year} != {end_year}"
            )

        items: list[Bar] = []
        for bar in bars:
            if not isinstance(bar, Bar):
                raise TypeError(f"Expected Bar, got {type(bar).__name__}")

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
    def range(self) -> TimeRange:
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
