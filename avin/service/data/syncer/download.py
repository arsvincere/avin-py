# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.service.data.syncer.task import DownloadTask, ManifestTasks
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class DownloadStep:
    def __init__(
        self,
        service: DataService,
        storage: MarketDataStorage,
        tasks: ManifestTasks,
    ) -> None:
        self._service = service
        self._storage = storage
        self._tasks = tasks

    def plan(
        self,
        manifest: DataToml,
        prefix: MarketDataKey | None,
        force: bool,
    ) -> list[DownloadTask]:
        result: list[DownloadTask] = []
        for info, md, year in self._tasks.native_items(manifest, prefix):
            task = DownloadTask(info, md, year)
            if force or not self._storage.is_exist(task.key):
                result.append(task)
        return result

    def apply(self, tasks: list[DownloadTask]) -> list[DownloadTask]:
        done: list[DownloadTask] = []
        for task in tasks:
            res = self._service.download(
                task.info.provider, task.info.iid, task.md, task.year
            )
            if not res.is_empty:
                done.append(task)
        return done
