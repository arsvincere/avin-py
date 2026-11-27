# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.data.bybit.facade import BybitProvider
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame


class Provider:
    @classmethod
    def available_market_data(cls, provider: DataProvider) -> set[MarketData]:
        match provider:
            case DataProvider.BYBIT:
                return BybitProvider.available_market_data()

        raise NotImplementedError(
            f"{provider} provider is not implemented yet"
        )

    @classmethod
    def first_available_time(
        cls, provider: DataProvider, i: InstrumentInfo, md: MarketData
    ) -> Time:
        match provider:
            case DataProvider.BYBIT:
                return BybitProvider.first_available_time(i, md)

        raise NotImplementedError(
            f"{provider} provider is not implemented yet"
        )

    @classmethod
    def fetch_instruments(
        cls, provider: DataProvider
    ) -> list[InstrumentPack]:
        match provider:
            case DataProvider.BYBIT:
                return BybitProvider.fetch_instruments()

        raise NotImplementedError(
            f"{provider} provider is not implemented yet"
        )

    @classmethod
    def fetch_bars(
        cls,
        provider: DataProvider,
        i: InstrumentInfo,
        tf: TimeFrame,
        tr: TimeRange,
    ) -> BarPack:
        match provider:
            case DataProvider.BYBIT:
                return BybitProvider.fetch_bars(i, tf, tr)

        raise NotImplementedError(
            f"{provider} provider is not implemented yet"
        )
