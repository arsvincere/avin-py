# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.service.data.syncer.task import ConvertTask, ManifestTasks
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class ConvertStep:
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
    ) -> list[ConvertTask]:
        result: list[ConvertTask] = []
        for info, source_md, target_md, year in self._tasks.derived_items(
            manifest, prefix
        ):
            task = ConvertTask(info, source_md, target_md, year)
            if force or self._needs_convert(task):
                result.append(task)
        return result

    def apply(self, tasks: list[ConvertTask]) -> list[ConvertTask]:
        done: list[ConvertTask] = []
        for task in tasks:
            res = self._service.convert(
                task.info.provider,
                task.info.iid,
                task.source_md,
                task.target_md,
                task.year,
            )
            if not res.is_empty:
                done.append(task)
        return done

    def _needs_convert(self, task: ConvertTask) -> bool:
        if not self._storage.is_exist(task.key):
            return True
        if not self._storage.is_exist(task.source_key):
            return False

        src_last = self._storage.last_time(task.source_key)
        dst_last = self._storage.last_time(task.key)
        if src_last is None or dst_last is None:
            return False

        target_tf = task.target_md.to_tf()
        return dst_last < target_tf.begin_frame(src_last)
