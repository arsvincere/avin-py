# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import polars as pl

from avin.api.instrument import Instrument
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.runtime.context import Context

type RangeArg = (
    TimeRange | tuple[Time, Time] | tuple[str, str] | Year | tuple[Year, Year]
)


class Data:
    @classmethod
    def load_df(
        cls,
        iid: str | InstrumentId,
        md: MarketData,
        time_range: RangeArg | None = None,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> pl.DataFrame:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)
        tr = _resolve_range(time_range)

        return ctx.service.data.load_df_range(info, md, tr)

    @classmethod
    def load_df_last(
        cls,
        iid: str | InstrumentId,
        md: MarketData,
        rows_count: int,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> pl.DataFrame:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)

        return ctx.service.data.load_df_last(info, md, rows_count)

    @classmethod
    def load_bars(
        cls,
        iid: str | InstrumentId,
        tf: TimeFrame,
        time_range: RangeArg | None = None,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> list[Bar]:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)
        tr = _resolve_range(time_range)

        return ctx.service.data.load_bars_range(info, tf, tr)

    @classmethod
    def load_bars_last(
        cls,
        iid: str | InstrumentId,
        tf: TimeFrame,
        count: int,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> list[Bar]:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)

        return ctx.service.data.load_bars_last(info, tf, count)

    @classmethod
    def append_bars(
        cls,
        iid: str | InstrumentId,
        tf: TimeFrame,
        bars: Sequence[Bar],
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> None:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)
        ctx.service.data.append_bars(info, tf, bars)


def _resolve_range(arg: RangeArg | None) -> TimeRange:
    if arg is None:
        return TimeRange(Time(0), Time.now())

    if isinstance(arg, TimeRange):
        return arg

    if isinstance(arg, Year):
        return TimeRange.from_year(arg)

    if isinstance(arg, tuple):
        begin, end = arg
        if isinstance(begin, Time) and isinstance(end, Time):
            return TimeRange(begin, end)

        if isinstance(begin, str) and isinstance(end, str):
            return TimeRange(Time.from_str(begin), Time.from_str(end))

        if isinstance(begin, Year) and isinstance(end, Year):
            return TimeRange.from_years(begin, end)

    raise ValueError(f"Unsupported time_range: {arg!r}")
