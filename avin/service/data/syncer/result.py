# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.service.data.converter import DataConverter
from avin.service.format import Align, format_int, format_table
from avin.service.instruments.service import InstrumentsService
from avin.service.provider import DataProvider
from avin.storage.data_key import DataKey
from avin.workspace.data_toml import DataProviderSet, DataToml


@dataclass(frozen=True, slots=True)
class DownloadTask:
    instrument: InstrumentInfo
    md: MarketData
    year: Year

    @property
    def key(self) -> DataKey:
        return DataKey(
            self.instrument.provider, self.instrument.iid, self.md, self.year
        )


@dataclass(frozen=True, slots=True)
class UpdateTask:
    instrument: InstrumentInfo
    md: MarketData
    year: Year

    @property
    def key(self) -> DataKey:
        return DataKey(
            self.instrument.provider, self.instrument.iid, self.md, self.year
        )


@dataclass(frozen=True, slots=True)
class ConvertTask:
    instrument: InstrumentInfo
    source_md: MarketData
    target_md: MarketData
    year: Year

    @property
    def source_key(self) -> DataKey:
        return DataKey(
            self.instrument.provider,
            self.instrument.iid,
            self.source_md,
            self.year,
        )

    @property
    def target_key(self) -> DataKey:
        return DataKey(
            self.instrument.provider,
            self.instrument.iid,
            self.target_md,
            self.year,
        )


@dataclass(frozen=True, slots=True)
class DataSyncResult:
    downloaded: tuple[DownloadTask, ...]
    updated: tuple[UpdateTask, ...]
    converted: tuple[ConvertTask, ...]
    is_status: bool = False

    def __post_init__(self) -> None:
        _check_tasks(self.downloaded, DownloadTask, "downloaded")
        _check_tasks(self.updated, UpdateTask, "updated")
        _check_tasks(self.converted, ConvertTask, "converted")

        if not isinstance(self.is_status, bool):
            raise TypeError(
                f"Expected bool for 'is_status', "
                f"got {type(self.is_status).__name__}"
            )

    @property
    def is_empty(self) -> bool:
        return not (self.downloaded or self.updated or self.converted)

    @property
    def total(self) -> int:
        return len(self.downloaded) + len(self.updated) + len(self.converted)

    def report(self) -> str:
        if self.is_empty:
            return "Everything is up to date."

        labels = (
            (
                ("To download", self.downloaded),
                ("To update", self.updated),
                ("To convert", self.converted),
            )
            if self.is_status
            else (
                ("Downloaded", self.downloaded),
                ("Updated", self.updated),
                ("Converted", self.converted),
            )
        )

        headers = ("Action", "Files")
        aligns: tuple[Align, ...] = ("left", "right")
        rows = [
            (label, format_int(len(tasks)))
            for label, tasks in labels
            if tasks
        ]
        summary_label = (
            "Total planned:" if self.is_status else "Total synced:"
        )
        summary = (summary_label, f"{format_int(self.total)} files")

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


class ManifestTasks:
    def __init__(self, instrument_service: InstrumentsService) -> None:
        self._instrument_service = instrument_service

    def validate(self, manifest: DataToml) -> None:
        for pset in manifest.sets:
            available = DataProvider.available_market_data(pset.provider)

            if (
                pset.tick_history_years > 0
                and MarketData.TICK not in available
            ):
                raise ValueError(
                    f"Cannot sync {MarketData.TICK} for {pset.provider}: "
                    "not supported by provider"
                )

            if pset.bar_history_years > 0:
                native_bars, derived_bars = _split_bars(pset, available)
                _resolve_sources(pset.provider, native_bars, derived_bars)

            for iid in pset.instruments:
                self._instrument_service.get_instrument(pset.provider, iid)

    def native_items(
        self, manifest: DataToml
    ) -> list[tuple[InstrumentInfo, MarketData, Year]]:
        current_year = Year.from_time(Time.now())
        result: list[tuple[InstrumentInfo, MarketData, Year]] = []

        for pset in manifest.sets:
            available = DataProvider.available_market_data(pset.provider)
            native_bars, _ = _split_bars(pset, available)
            specs = _native_specs(pset, native_bars)

            for iid in pset.instruments:
                info = self._instrument_service.get_instrument(
                    pset.provider, iid
                )
                for md, history_years in specs:
                    for y in _target_years(
                        info, md, history_years, current_year
                    ):
                        result.append((info, md, y))

        return result

    def derived_items(
        self, manifest: DataToml
    ) -> list[tuple[InstrumentInfo, MarketData, MarketData, Year]]:
        current_year = Year.from_time(Time.now())
        result: list[tuple[InstrumentInfo, MarketData, MarketData, Year]] = []

        for pset in manifest.sets:
            if pset.bar_history_years == 0:
                continue

            available = DataProvider.available_market_data(pset.provider)
            native_bars, derived_bars = _split_bars(pset, available)
            sources = _resolve_sources(
                pset.provider, native_bars, derived_bars
            )

            for iid in pset.instruments:
                info = self._instrument_service.get_instrument(
                    pset.provider, iid
                )
                for target_md, source_md in sources.items():
                    for y in _target_years(
                        info, source_md, pset.bar_history_years, current_year
                    ):
                        result.append((info, source_md, target_md, y))

        return result


def _check_tasks(tasks: object, task_type: type, name: str) -> None:
    if not isinstance(tasks, tuple):
        raise TypeError(
            f"Expected tuple for '{name}', got {type(tasks).__name__}"
        )

    for task in tasks:
        if not isinstance(task, task_type):
            raise TypeError(
                f"Expected {task_type.__name__} in '{name}', "
                f"got {type(task).__name__}"
            )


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


def _native_specs(
    pset: DataProviderSet,
    native_bars: list[MarketData],
) -> list[tuple[MarketData, int]]:
    items: list[tuple[MarketData, int]] = []
    if pset.bar_history_years > 0:
        items.extend((md, pset.bar_history_years) for md in native_bars)
    if pset.tick_history_years > 0:
        items.append((MarketData.TICK, pset.tick_history_years))
    return items


def _split_bars(
    pset: DataProviderSet, available: set[MarketData]
) -> tuple[list[MarketData], list[MarketData]]:
    native: list[MarketData] = []
    derived: list[MarketData] = []
    for tf in sorted(set(pset.bar_timeframes)):
        md = MarketData.from_tf(tf)
        if md in available:
            native.append(md)
        else:
            derived.append(md)
    return native, derived


def _resolve_sources(
    provider: Provider,
    native_bars: list[MarketData],
    derived_bars: list[MarketData],
) -> dict[MarketData, MarketData]:
    sources: dict[MarketData, MarketData] = {}
    for target_md in derived_bars:
        candidates = [
            src
            for src in native_bars
            if DataConverter.can_convert(src, target_md)
        ]
        if not candidates:
            raise ValueError(
                f"Cannot sync {target_md} for {provider}: "
                "no suitable source timeframe in data.toml"
            )
        sources[target_md] = max(candidates, key=lambda m: m.to_tf())
    return sources
