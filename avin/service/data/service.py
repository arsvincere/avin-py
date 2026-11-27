# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.year import Year
from avin.service.data.converter import DataConverter
from avin.service.data.downloader import DataDownloader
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
from avin.service.data.updater import DataUpdater
from avin.service.instrument.service import InstrumentService
from avin.service.provider import DataProvider
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml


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

    def info(self, provider: Provider | None = None) -> DataInfoResult:
        if provider is not None and not isinstance(provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(provider).__name__}"
            )

        prefix = MarketDataKey(provider) if provider is not None else None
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
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(provider).__name__}"
            )
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )
        if not isinstance(md, MarketData):
            raise TypeError(f"Expected MarketData, got {type(md).__name__}")
        if year is not None and not isinstance(year, Year):
            raise TypeError(f"Expected Year, got {type(year).__name__}")

        if md not in DataProvider.available_market_data(provider):
            raise ValueError(f"{provider} does not support {md}")

        downloader = DataDownloader(self._storage, self._instrument_service)
        return downloader.download(provider, iid, md, year)

    def convert(
        self,
        provider: Provider,
        iid: InstrumentId,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(provider).__name__}"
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

        converter = DataConverter(self._storage, self._instrument_service)
        return converter.convert(provider, iid, source, target, year)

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

        updater = DataUpdater(self._storage, self._instrument_service)
        return updater.update(prefix)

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
