# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from avin.data.bybit.facade import BybitProvider
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year
from avin.service.data.codec import bars_to_df
from avin.service.data.result import (
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
)
from avin.service.instrument.service import InstrumentService
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

log = logging.getLogger(__name__)


class DataService:
    def __init__(
        self,
        storage: MarketDataStorage,
        instrument_service: InstrumentService,
    ) -> None:
        if not isinstance(storage, MarketDataStorage):
            raise TypeError(
                f"Expected MarketDataStorage, got {type(storage).__name__}"
            )
        if not isinstance(instrument_service, InstrumentService):
            raise TypeError(
                f"Expected InstrumentService, "
                f"got {type(instrument_service).__name__}"
            )

        self._storage = storage
        self._instrument_service = instrument_service

    def info(self, provider: DataProvider | None = None) -> DataInfoResult:
        if provider is not None and not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        prefix = MarketDataKey(provider) if provider is not None else None
        items = tuple(
            (key, self._storage.size(key))
            for key in self._storage.keys(prefix)
        )

        return DataInfoResult(items)

    def download(
        self,
        provider: DataProvider,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )
        if not isinstance(md, MarketData):
            raise TypeError(f"Expected MarketData, got {type(md).__name__}")
        if year is not None and not isinstance(year, Year):
            raise TypeError(f"Expected Year, got {type(year).__name__}")

        if md not in _available_market_data(provider):
            raise ValueError(f"{provider} does not support {md}")

        i = self._instrument_service.get_instrument(provider, iid)

        match md:
            case (
                MarketData.BAR_1M
                | MarketData.BAR_5M
                | MarketData.BAR_10M
                | MarketData.BAR_15M
                | MarketData.BAR_1H
                | MarketData.BAR_4H
                | MarketData.BAR_DAY
                | MarketData.BAR_WEEK
                | MarketData.BAR_MONTH
            ):
                return self._download_bars(i, md, year)
            case MarketData.TICK:
                return self._download_ticks(i, md, year)
            case _:
                raise NotImplementedError(
                    f"Download for {md} is not implemented"
                )

        if md.is_bar:
            return self._download_bars(i, md, year)
        if md.is_tick:
            return self._download_ticks(i, md, year)

        raise NotImplementedError(f"Download for {md} is not implemented")

    def prune(self, manifest: DataToml) -> DataPruneResult:
        if not isinstance(manifest, DataToml):
            raise TypeError(
                f"Expected DataToml, got {type(manifest).__name__}"
            )

        removed: list[tuple[MarketDataKey, int]] = []
        for key in self._storage.keys():
            assert key.iid is not None
            assert key.md is not None
            assert key.year is not None
            if manifest.is_allowed(key.provider, key.iid, key.md, key.year):
                continue

            file_size = self._storage.size(key)
            self._storage.delete(key)
            removed.append((key, file_size))

        return DataPruneResult(tuple(removed))

    def delete(self, key: MarketDataKey) -> DataDeleteResult:
        if not isinstance(key, MarketDataKey):
            raise TypeError(
                f"Expected MarketDataKey, got {type(key).__name__}"
            )

        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        return DataDeleteResult(key, existed)

    def _download_bars(
        self,
        i: InstrumentInfo,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        provider = i.provider
        tf = md.to_tf()
        begin = _first_available_time(provider, i, md)
        end = tf.begin_frame(Time.now())

        if year is not None:
            years = [year]
        elif begin < end:
            years = TimeRange(begin, end).years()
        else:
            years = []

        saved_packs: list[BarPack] = []
        for y in years:
            y_tr = y.time_range()
            b = max(y_tr.begin, begin)
            e = min(y_tr.end, end)
            if b >= e:
                continue

            tr = TimeRange(b, e)
            pack = _fetch_bars(provider, i, tf, tr)
            if pack.is_empty:
                log.warning(f"No data for {provider} {i} {tf} {tr}")
                continue

            key = MarketDataKey(provider, i.iid, md, y)
            df = bars_to_df(pack)
            self._storage.save(key, df)
            saved_packs.append(pack)

        return DataDownloadResult(i, md, tuple(saved_packs))

    def _download_ticks(
        self,
        i: InstrumentInfo,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        raise NotImplementedError("Ticks download is not implemented yet")


def _available_market_data(provider: DataProvider) -> list[MarketData]:
    match provider:
        case DataProvider.BYBIT:
            return BybitProvider.available_market_data()
        case DataProvider.TBANK:
            raise NotImplementedError(
                "T-Bank provider is not implemented yet"
            )
        case DataProvider.MOEXALGO:
            raise NotImplementedError(
                "MOEXALGO provider is not implemented yet"
            )


def _first_available_time(
    provider: DataProvider, i: InstrumentInfo, md: MarketData
) -> Time:
    match provider:
        case DataProvider.BYBIT:
            return BybitProvider.first_available_time(i, md)
        case DataProvider.TBANK:
            raise NotImplementedError(
                "T-Bank provider is not implemented yet"
            )
        case DataProvider.MOEXALGO:
            raise NotImplementedError(
                "MOEXALGO provider is not implemented yet"
            )


def _fetch_bars(
    provider: DataProvider, i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
) -> BarPack:
    match provider:
        case DataProvider.BYBIT:
            return BybitProvider.fetch_bars(i, tf, tr)
        case DataProvider.TBANK:
            raise NotImplementedError(
                "T-Bank provider is not implemented yet"
            )
        case DataProvider.MOEXALGO:
            raise NotImplementedError(
                "MOEXALGO provider is not implemented yet"
            )
