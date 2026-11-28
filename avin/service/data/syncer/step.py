# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.service.data.converter import DataConverter
from avin.service.data.downloader import DataDownloader
from avin.service.data.syncer.result import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.data.updater import DataUpdater
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage


class DownloadStep:
    def __init__(
        self,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._downloader = DataDownloader(storage, instrument_service)

    def apply(self, tasks: Iterable[DownloadTask]) -> list[DownloadTask]:
        done: list[DownloadTask] = []
        for task in tasks:
            res = self._downloader.download(
                task.instrument.provider,
                task.instrument.iid,
                task.md,
                task.year,
            )
            if not res.is_empty:
                done.append(task)
        return done


class UpdateStep:
    def __init__(
        self,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._updater = DataUpdater(storage, instrument_service)

    def apply(self, tasks: Iterable[UpdateTask]) -> list[UpdateTask]:
        done: list[UpdateTask] = []
        for task in tasks:
            res = self._updater.update(task.md_key)
            if not res.is_empty:
                done.append(task)
        return done


class ConvertStep:
    def __init__(
        self,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._converter = DataConverter(storage, instrument_service)

    def apply(self, tasks: Iterable[ConvertTask]) -> list[ConvertTask]:
        done: list[ConvertTask] = []
        for task in tasks:
            res = self._converter.convert(
                task.instrument.provider,
                task.instrument.iid,
                task.source_md,
                task.target_md,
                task.year,
            )
            if not res.is_empty:
                done.append(task)
        return done
