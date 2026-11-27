# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

import polars as pl

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.service.data.converter import Converter
from avin.service.data.df import bars_from_df, bars_to_df
from avin.service.data.provider import Provider
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
    DataSyncResult,
    DataUpdateResult,
)
from avin.service.data.syncer.syncer import DataSyncer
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

        if md not in Provider.available_market_data(provider):
            raise ValueError(f"{provider} does not support {md}")

        i = self._instrument_service.get_instrument(provider, iid)

        if md.is_bar:
            return self._download_bars(i, md, year)
        if md.is_tick:
            return self._download_ticks(i, md, year)

        raise NotImplementedError(f"Download for {md} is not implemented")

    def convert(
        self,
        provider: DataProvider,
        iid: InstrumentId,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )
        if not isinstance(source, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(source).__name__}"
            )
        if not isinstance(target, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(target).__name__}"
            )
        if year is not None and not isinstance(year, Year):
            raise TypeError(f"Expected Year, got {type(year).__name__}")

        if not Converter.can_convert(source, target):
            raise ValueError(f"Cannot convert {source} to {target}")

        i = self._instrument_service.get_instrument(provider, iid)

        if year is not None:
            src_key = MarketDataKey(provider, iid, source, year)
            years = [year] if self._storage.is_exist(src_key) else []
        else:
            md_key = MarketDataKey(provider, iid, source)
            years = self._storage.available_years(md_key)

        if not years:
            return DataConvertResult(i, source, target, ())

        if source.is_bar and target.is_bar:
            return self._convert_bars(i, source, target, years)
        if source.is_tick:
            return self._convert_ticks(i, source, target, years)

        raise NotImplementedError(
            f"Conversion from {source} to {target} is not implemented"
        )

    def update(self, prefix: MarketDataKey | None = None) -> DataUpdateResult:
        if prefix is not None:
            if not isinstance(prefix, MarketDataKey):
                raise TypeError(
                    f"Expected MarketDataKey, got {type(prefix).__name__}"
                )
            if not prefix.is_dir:
                raise ValueError(
                    f"Expected directory MarketDataKey, got '{prefix}'"
                )

        md_keys: list[MarketDataKey] = []
        seen: set[MarketDataKey] = set()
        for key in self._storage.keys(prefix):
            md_key = MarketDataKey(key.provider, key.iid, key.md)
            if md_key not in seen:
                seen.add(md_key)
                md_keys.append(md_key)

        saved_packs: list[BarPack] = []
        for md_key in md_keys:
            assert md_key.iid is not None
            assert md_key.md is not None
            provider = md_key.provider
            iid = md_key.iid
            md = md_key.md

            if md not in Provider.available_market_data(provider):
                log.warning(
                    f"Skipped update for {provider} {iid} {md}: "
                    "not supported directly by provider"
                )
                continue

            if md.is_bar:
                packs = self._update_bars(md_key)
                saved_packs.extend(packs)
            elif md is MarketData.TICK:
                packs = self._update_ticks(md_key)
                saved_packs.extend(packs)
            else:
                raise NotImplementedError(
                    f"Update for {md} is not implemented"
                )

        return DataUpdateResult(tuple(saved_packs))

    def delete(self, key: MarketDataKey) -> DataDeleteResult:
        if not isinstance(key, MarketDataKey):
            raise TypeError(
                f"Expected MarketDataKey, got {type(key).__name__}"
            )

        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        return DataDeleteResult(key, existed)

    def sync(
        self,
        manifest: DataToml,
        *,
        prefix: MarketDataKey | None = None,
        force: bool = False,
        status: bool = False,
    ) -> DataSyncResult:
        syncer = DataSyncer(self, self._storage, self._instrument_service)
        return syncer.sync(
            manifest, prefix=prefix, force=force, status=status
        )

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

    def _download_bars(
        self,
        i: InstrumentInfo,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        provider = i.provider
        tf = md.to_tf()
        begin = Provider.first_available_time(provider, i, md)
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
            pack = Provider.fetch_bars(provider, i, tf, tr)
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

    def _convert_bars(
        self,
        i: InstrumentInfo,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        in_tf = source.to_tf()
        out_tf = target.to_tf()

        saved_packs: list[BarPack] = []
        for y in years:
            src_key = MarketDataKey(i.provider, i.iid, source, y)
            bars = bars_from_df(self._storage.load(src_key))
            out_bars = Converter.convert_bars(bars, in_tf, out_tf)

            pack = BarPack(i, out_tf, y.time_range(), out_bars)
            dst_key = MarketDataKey(i.provider, i.iid, target, y)
            self._storage.save(dst_key, bars_to_df(pack))

            saved_packs.append(pack)

        return DataConvertResult(i, source, target, tuple(saved_packs))

    def _convert_ticks(
        self,
        i: InstrumentInfo,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        raise NotImplementedError("Ticks conversion is not implemented yet")

    def _update_bars(self, md_key: MarketDataKey) -> list[BarPack]:
        assert md_key.iid is not None
        assert md_key.md is not None
        provider = md_key.provider
        iid = md_key.iid
        md = md_key.md

        last_t = self._storage.last_time(md_key)
        if last_t is None:
            return []

        tf = md.to_tf()
        begin = tf.end_frame(last_t)
        end = tf.begin_frame(Time.now())
        if begin >= end:
            return []

        i = self._instrument_service.get_instrument(provider, iid)
        saved_packs: list[BarPack] = []

        for y in TimeRange(begin, end).years():
            y_tr = y.time_range()
            b = max(y_tr.begin, begin)
            e = min(y_tr.end, end)
            if b >= e:
                continue

            tr = TimeRange(b, e)
            pack = Provider.fetch_bars(provider, i, tf, tr)
            if pack.is_empty:
                log.warning(f"No new data for {provider} {i} {tf} {tr}")
                continue

            year_key = MarketDataKey(provider, iid, md, y)
            new_df = bars_to_df(pack)
            if self._storage.is_exist(year_key):
                old_df = self._storage.load(year_key)
                df = pl.concat([old_df, new_df])
            else:
                df = new_df

            self._storage.save(year_key, df)
            saved_packs.append(pack)

        return saved_packs

    def _update_ticks(self, md_key: MarketDataKey) -> list[BarPack]:
        raise NotImplementedError("Ticks update is not implemented yet")
