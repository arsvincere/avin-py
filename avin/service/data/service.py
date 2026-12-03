# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl

from avin.domain.asset.loader import Loader
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.converter import DataConverter
from avin.service.data.df import bars_from_df
from avin.service.data.downloader import DataDownloader
from avin.service.data.loader import DataLoader
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
    DataUpdateResult,
)
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.syncer import DataSyncer
from avin.service.data.updater import DataUpdater
from avin.service.instruments.service import InstrumentsService
from avin.service.provider import DataProvider
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data_toml import DataToml


class DataService:
    def __init__(
        self,
        storage: DataStorage,
        instruments_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instruments = instruments_service

    def info(self, provider: Provider | None = None) -> DataInfoResult:
        prefix = DataKey(provider) if provider is not None else None
        items = tuple(
            (key, self._storage.size(key))
            for key in self._storage.keys(prefix)
        )

        return DataInfoResult(items)

    def download(
        self,
        provider: Provider,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        if md not in DataProvider.available_market_data(provider):
            raise ValueError(f"{provider} does not support {md}")

        downloader = DataDownloader(self._storage, self._instruments)

        return downloader.download(provider, iid, md, year)

    def convert(
        self,
        provider: Provider,
        iid: InstrumentId,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        converter = DataConverter(self._storage, self._instruments)

        return converter.convert(provider, iid, source, target, year)

    # TODO: не юзай в кли DataKey - передавай от туда p iid md
    # сборку ключа делает сервис
    def update(self, prefix: DataKey | None = None) -> DataUpdateResult:
        if prefix is not None:
            if not prefix.is_dir:
                raise ValueError(
                    f"Expected directory DataKey, got '{prefix}'"
                )

        updater = DataUpdater(self._storage, self._instruments)
        return updater.update(prefix)

    def delete(self, key: DataKey) -> DataDeleteResult:
        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)

        return DataDeleteResult(key, existed)

    def sync(
        self,
        manifest: DataToml,
        *,
        force: bool = False,
        status: bool = False,
    ) -> DataSyncResult:
        syncer = DataSyncer(self._storage, self._instruments)

        return syncer.sync(manifest, force, status)

    def prune(self, manifest: DataToml) -> DataPruneResult:
        removed: list[tuple[DataKey, int]] = []
        for key in self._storage.keys():
            provider, iid, md, year = key.as_provider_iid_md_year()
            if manifest.is_allowed(provider, iid, md, year):
                continue

            file_size = self._storage.size(key)
            self._storage.delete(key)
            removed.append((key, file_size))

        return DataPruneResult(tuple(removed))

    def loader(
        self,
        info: InstrumentInfo,
        default_bars_count: int,
    ) -> Loader:
        return DataLoader(info, self._storage, default_bars_count)

    def load_df_last(
        self,
        i: InstrumentInfo,
        md: MarketData,
        count: int,
    ) -> pl.DataFrame:
        md_key = DataKey(i.provider, i.iid, md)
        df = self._storage.load_last(md_key, count)
        if df is None:
            raise LookupError(f"No data found for '{i}' ({md})")

        return df

    def load_df_range(
        self,
        i: InstrumentInfo,
        md: MarketData,
        time_range: TimeRange,
    ) -> pl.DataFrame:
        md_key = DataKey(i.provider, i.iid, md)
        df = self._storage.load_range(md_key, time_range)
        if df is None:
            raise LookupError(
                f"No data found for '{i.iid}' ({md}) in {time_range}"
            )

        return df

    def load_bars_last(
        self,
        i: InstrumentInfo,
        tf: TimeFrame,
        count: int,
    ) -> list[Bar]:
        df = self.load_df_last(i, MarketData.from_tf(tf), count)

        return bars_from_df(df)

    def load_bars_range(
        self,
        info: InstrumentInfo,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        df = self.load_df_range(info, MarketData.from_tf(tf), time_range)

        return bars_from_df(df)
