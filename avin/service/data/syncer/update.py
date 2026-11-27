# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.domain.data.market_data import MarketData
from avin.domain.time import Time
from avin.service.data.syncer.task import ManifestTasks, UpdateTask
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class UpdateStep:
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
    ) -> list[UpdateTask]:
        if force:
            return []

        now = Time.now()
        result: list[UpdateTask] = []

        for info, md, year in self._tasks.native_items(manifest, prefix):
            task = UpdateTask(info, md, year)
            if not self._storage.is_exist(task.key):
                continue

            md_key = MarketDataKey(info.provider, info.iid, md)
            last_t = self._storage.last_time(md_key)
            assert last_t is not None

            next_begin, end = _update_bounds(md, last_t, now)
            y_end = min(year.time_range().end, end)
            if next_begin < y_end:
                result.append(task)

        return result

    def apply(self, tasks: list[UpdateTask]) -> list[UpdateTask]:
        by_key = {task.key: task for task in tasks}
        md_keys: list[MarketDataKey] = []
        seen: set[MarketDataKey] = set()
        for task in tasks:
            md_key = MarketDataKey(task.info.provider, task.info.iid, task.md)
            if md_key not in seen:
                seen.add(md_key)
                md_keys.append(md_key)

        done: list[UpdateTask] = []
        for md_key in md_keys:
            assert md_key.md is not None
            res = self._service.update(md_key)
            for pack in res.packs:
                file_key = MarketDataKey(
                    pack.instrument.provider,
                    pack.instrument.iid,
                    md_key.md,
                    pack.year,
                )
                task = by_key.get(file_key)
                if task is not None:
                    done.append(task)

        return done


def _update_bounds(
    md: MarketData, last_t: Time, now: Time
) -> tuple[Time, Time]:
    if md.is_bar:
        tf = md.to_tf()
        return tf.end_frame(last_t), tf.begin_frame(now)
    return Time(last_t.ts + 1), now
