# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.data.bybit.facade import BybitProvider
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame


class DataProvider:
    @classmethod
    def available_market_data(cls, provider: Provider) -> set[MarketData]:
        match provider:
            case Provider.BYBIT:
                return BybitProvider.available_market_data()

        raise NotImplementedError(
            f"{provider} provider is not implemented yet"
        )

    @classmethod
    def first_available_time(cls, i: InstrumentInfo, md: MarketData) -> Time:
        match i.provider:
            case Provider.BYBIT:
                return BybitProvider.first_available_time(i, md)

        raise NotImplementedError(
            f"{i.provider} provider is not implemented yet"
        )

    @classmethod
    def fetch_instruments(cls, p: Provider) -> list[InstrumentPack]:
        match p:
            case Provider.BYBIT:
                return BybitProvider.fetch_instruments()

        raise NotImplementedError(f"{p} provider is not implemented yet")

    @classmethod
    def fetch_bars(
        cls,
        i: InstrumentInfo,
        tf: TimeFrame,
        tr: TimeRange,
    ) -> BarPack:
        match i.provider:
            case Provider.BYBIT:
                return BybitProvider.fetch_bars(i, tf, tr)

        raise NotImplementedError(
            f"{i.provider} provider is not implemented yet"
        )
