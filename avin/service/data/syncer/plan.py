# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.service.instruments.service import InstrumentsService
from avin.service.provider import DataProvider
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data_toml import DataToml, ProviderConfig


class SyncPlan:
    def __init__(
        self,
        manifest: DataToml,
        storage: DataStorage,
        instrument_service: InstrumentsService,
        force: bool = False,
    ) -> None:
        self._storage = storage
        self._instrument_service = instrument_service
        self._force = force
        self._now = Time.now()
        self._current_year = Year.from_time(self._now)

        self._downloads: list[DownloadTask] = []
        self._updates: list[UpdateTask] = []
        self._converts: list[ConvertTask] = []

        for cfg in manifest.configs:
            self._plan_provider(cfg)

    @property
    def download_tasks(self) -> tuple[DownloadTask, ...]:
        return tuple(self._downloads)

    @property
    def update_tasks(self) -> tuple[UpdateTask, ...]:
        return tuple(self._updates)

    @property
    def convert_tasks(self) -> tuple[ConvertTask, ...]:
        return tuple(self._converts)

    def to_status_result(self) -> DataSyncResult:
        return DataSyncResult(
            downloaded=self.download_tasks,
            updated=self.update_tasks,
            converted=self.convert_tasks,
            is_status=True,
        )

    def _plan_provider(self, cfg: ProviderConfig) -> None:
        available = DataProvider.available_market_data(cfg.provider)
        for md in cfg.download:
            if md not in available:
                raise ValueError(
                    f"Cannot sync {md} for {cfg.provider}: "
                    "not supported by provider"
                )

        for iid in cfg.instruments:
            info = self._instrument_service.get_instrument(cfg.provider, iid)
            self._plan_downloads(info, cfg)
            self._plan_converts(info, cfg)

    def _plan_downloads(self, i: InstrumentInfo, cfg: ProviderConfig) -> None:
        for md in cfg.download:
            first_year = cfg.first_year(md)
            assert first_year is not None

            has_downloads = False
            for y in _target_years(i, md, first_year, self._current_year):
                task = DownloadTask(i, md, y)
                if self._need_download(task):
                    self._downloads.append(task)
                    has_downloads = True

            if not has_downloads and self._need_update(i, md):
                self._updates.append(UpdateTask(i, md))

    def _plan_converts(self, i: InstrumentInfo, cfg: ProviderConfig) -> None:
        for source, target in cfg.convert:
            first_year = cfg.first_year(source)
            assert first_year is not None

            for y in _target_years(i, source, first_year, self._current_year):
                task = ConvertTask(i, source, target, y)
                if self._need_convert(task):
                    self._converts.append(task)

    def _need_download(self, task: DownloadTask) -> bool:
        if self._force:
            return True

        return not self._storage.is_exist(task.key)

    def _need_update(self, i: InstrumentInfo, md: MarketData) -> bool:
        if self._force:
            return False

        md_key = DataKey(i.provider, i.iid, md)
        last_t = self._storage.last_time(md_key)
        if last_t is None:
            return False

        if md.is_bar:
            tf = md.to_tf()
            return tf.end_frame(last_t) < tf.begin_frame(self._now)

        return Time(last_t.ts + 1) < self._now

    def _need_convert(self, task: ConvertTask) -> bool:
        if self._force:
            return True

        if not self._storage.is_exist(task.target_key):
            return True

        src_last = self._storage.last_time(task.source_key)
        dst_last = self._storage.last_time(task.target_key)
        assert src_last is not None
        assert dst_last is not None

        target_tf = task.target_md.to_tf()
        return dst_last < target_tf.begin_frame(src_last)


def _target_years(
    i: InstrumentInfo,
    md: MarketData,
    first_year: Year,
    current_year: Year,
) -> list[Year]:
    avail = DataProvider.available_range(i, md)
    if avail is None:
        return []

    wanted = TimeRange.from_years(first_year, current_year)
    effective = avail.intersect(wanted)

    return effective.to_years() if effective is not None else []
