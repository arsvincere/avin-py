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
from avin.service.data.converter import DataConverter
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
from avin.workspace.data_toml import DataProviderSet, DataToml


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

        for pset in manifest.sets:
            self._plan_provider(pset)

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

    def _plan_provider(self, pset: DataProviderSet) -> None:
        available = DataProvider.available_market_data(pset.provider)
        _validate_set(pset, available)

        native_specs = _native_specs(pset, available)
        sources = _derived_sources(pset, available)

        for iid in pset.instruments:
            info = self._instrument_service.get_instrument(pset.provider, iid)
            self._plan_native(info, native_specs)
            self._plan_derived(info, sources, pset.bar_history_years)

    def _plan_native(
        self,
        info: InstrumentInfo,
        specs: list[tuple[MarketData, int]],
    ) -> None:
        for md, history_years in specs:
            years = _target_years(info, md, history_years, self._current_year)

            for y in years:
                task = DownloadTask(info, md, y)
                if _need_download(self._storage, task, self._force):
                    self._downloads.append(task)

            if _need_update(self._storage, info, md, self._now, self._force):
                self._updates.append(UpdateTask(info, md))

    def _plan_derived(
        self,
        info: InstrumentInfo,
        sources: dict[MarketData, MarketData],
        history_years: int,
    ) -> None:
        for target_md, source_md in sources.items():
            years = _target_years(
                info, source_md, history_years, self._current_year
            )
            for y in years:
                task = ConvertTask(info, source_md, target_md, y)
                if _need_convert(self._storage, task, self._force):
                    self._converts.append(task)


def _validate_set(pset: DataProviderSet, available: set[MarketData]) -> None:
    if pset.tick_history_years > 0 and MarketData.TICK not in available:
        raise ValueError(
            f"Cannot sync {MarketData.TICK} for {pset.provider}: "
            "not supported by provider"
        )


def _native_specs(
    pset: DataProviderSet, available: set[MarketData]
) -> list[tuple[MarketData, int]]:
    items: list[tuple[MarketData, int]] = []
    if pset.bar_history_years > 0:
        for tf in sorted(set(pset.bar_timeframes)):
            md = MarketData.from_tf(tf)
            if md in available:
                items.append((md, pset.bar_history_years))
    if pset.tick_history_years > 0:
        items.append((MarketData.TICK, pset.tick_history_years))
    return items


def _derived_sources(
    pset: DataProviderSet, available: set[MarketData]
) -> dict[MarketData, MarketData]:
    if pset.bar_history_years == 0:
        return {}

    native_bars: list[MarketData] = []
    derived_bars: list[MarketData] = []
    for tf in sorted(set(pset.bar_timeframes)):
        md = MarketData.from_tf(tf)
        if md in available:
            native_bars.append(md)
        else:
            derived_bars.append(md)

    sources: dict[MarketData, MarketData] = {}
    for target_md in derived_bars:
        candidates = [
            src
            for src in native_bars
            if DataConverter.can_convert(src, target_md)
        ]
        if not candidates:
            raise ValueError(
                f"Cannot sync {target_md} for {pset.provider}: "
                "no suitable source timeframe in data.toml"
            )
        sources[target_md] = max(candidates, key=lambda m: m.to_tf())
    return sources


def _target_years(
    info: InstrumentInfo,
    md: MarketData,
    history_years: int,
    current_year: Year,
) -> list[Year]:
    avail = DataProvider.available_range(info, md)
    if avail is None:
        return []

    min_year = Year(current_year.value - history_years + 1)
    wanted = TimeRange.from_years(min_year, current_year)
    effective = avail.intersect(wanted)
    return effective.to_years() if effective is not None else []


def _need_download(
    storage: DataStorage, task: DownloadTask, force: bool
) -> bool:
    if force:
        return True

    return not storage.is_exist(task.key)


def _need_update(
    storage: DataStorage,
    info: InstrumentInfo,
    md: MarketData,
    now: Time,
    force: bool,
) -> bool:
    if force:
        return False

    md_key = DataKey(info.provider, info.iid, md)
    last_t = storage.last_time(md_key)
    if last_t is None:
        return False

    if md.is_bar:
        tf = md.to_tf()
        return tf.end_frame(last_t) < tf.begin_frame(now)

    return Time(last_t.ts + 1) < now


def _need_convert(
    storage: DataStorage, task: ConvertTask, force: bool
) -> bool:
    if force:
        return True

    if not storage.is_exist(task.target_key):
        return True
    if not storage.is_exist(task.source_key):
        return False

    src_last = storage.last_time(task.source_key)
    dst_last = storage.last_time(task.target_key)
    assert src_last is not None
    assert dst_last is not None

    target_tf = task.target_md.to_tf()
    return dst_last < target_tf.begin_frame(src_last)
