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
from avin.service.data.syncer.result import ManifestTasks, UpdateTask
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class UpdateStep:
    def __init__(
        self,
        service: DataService,
        storage: DataStorage,
        tasks: ManifestTasks,
    ) -> None:
        self._service = service
        self._storage = storage
        self._tasks = tasks

    def plan(self, manifest: DataToml, force: bool) -> list[UpdateTask]:
        if force:
            return []

        now = Time.now()
        result: list[UpdateTask] = []

        for info, md, year in self._tasks.native_items(manifest):
            task = UpdateTask(info, md, year)
            if not self._storage.is_exist(task.key):
                continue

            md_key = DataKey(info.provider, info.iid, md)
            last_t = self._storage.last_time(md_key)
            assert last_t is not None

            next_begin, end = _update_bounds(md, last_t, now)
            y_end = min(year.end, end)
            if next_begin < y_end:
                result.append(task)

        return result

    def apply(self, tasks: list[UpdateTask]) -> list[UpdateTask]:
        by_key = {task.key: task for task in tasks}
        md_keys = list(
            dict.fromkeys(
                DataKey(t.instrument.provider, t.instrument.iid, t.md)
                for t in tasks
            )
        )

        done: list[UpdateTask] = []
        for md_key in md_keys:
            _, _, md = md_key.as_provider_iid_md()
            res = self._service.update(md_key)
            for pack in res.packs:
                file_key = DataKey(
                    pack.instrument.provider,
                    pack.instrument.iid,
                    md,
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
