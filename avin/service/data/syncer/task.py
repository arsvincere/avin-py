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
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.year import Year
from avin.service.instrument.service import InstrumentService
from avin.service.provider import DataProvider
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataProviderSet, DataToml


@dataclass(frozen=True, slots=True)
class DownloadTask:
    info: InstrumentInfo
    md: MarketData
    year: Year

    @property
    def key(self) -> MarketDataKey:
        return MarketDataKey(
            self.info.provider, self.info.iid, self.md, self.year
        )


@dataclass(frozen=True, slots=True)
class UpdateTask:
    info: InstrumentInfo
    md: MarketData
    year: Year

    @property
    def key(self) -> MarketDataKey:
        return MarketDataKey(
            self.info.provider, self.info.iid, self.md, self.year
        )


@dataclass(frozen=True, slots=True)
class ConvertTask:
    info: InstrumentInfo
    source_md: MarketData
    target_md: MarketData
    year: Year

    @property
    def source_key(self) -> MarketDataKey:
        return MarketDataKey(
            self.info.provider, self.info.iid, self.source_md, self.year
        )

    @property
    def key(self) -> MarketDataKey:
        return MarketDataKey(
            self.info.provider, self.info.iid, self.target_md, self.year
        )


class ManifestTasks:
    def __init__(self, instrument_service: InstrumentService) -> None:
        self._instrument_service = instrument_service

    def validate(
        self, manifest: DataToml, prefix: MarketDataKey | None
    ) -> None:
        for pset in _filter_sets(manifest, prefix):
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

            for iid in _filter_iid(pset, prefix):
                self._instrument_service.get_instrument(pset.provider, iid)

    def native_items(
        self, manifest: DataToml, prefix: MarketDataKey | None
    ) -> list[tuple[InstrumentInfo, MarketData, Year]]:
        now = Time.now()
        current_year = Year.from_time(now).value
        result: list[tuple[InstrumentInfo, MarketData, Year]] = []

        for pset in _filter_sets(manifest, prefix):
            available = DataProvider.available_market_data(pset.provider)
            native_bars, _ = _split_bars(pset, available)
            items = _native_specs(pset, native_bars, prefix)

            for iid in _filter_iid(pset, prefix):
                info = self._instrument_service.get_instrument(
                    pset.provider, iid
                )
                for md, history_years in items:
                    end = md.to_tf().begin_frame(now) if md.is_bar else now
                    first_t = DataProvider.first_available_time(info, md)
                    if first_t >= end:
                        continue

                    min_year = max(
                        current_year - history_years + 1,
                        Year.from_time(first_t).value,
                    )
                    for y in _select_years(min_year, current_year, prefix):
                        result.append((info, md, y))

        return result

    def derived_items(
        self, manifest: DataToml, prefix: MarketDataKey | None
    ) -> list[tuple[InstrumentInfo, MarketData, MarketData, Year]]:
        now = Time.now()
        current_year = Year.from_time(now).value
        result: list[tuple[InstrumentInfo, MarketData, MarketData, Year]] = []

        for pset in _filter_sets(manifest, prefix):
            if pset.bar_history_years == 0:
                continue

            available = DataProvider.available_market_data(pset.provider)
            native_bars, derived_bars = _split_bars(pset, available)
            sources = _resolve_sources(
                pset.provider, native_bars, derived_bars
            )
            items = [
                (target_md, source_md)
                for target_md, source_md in sources.items()
                if prefix is None or prefix.md in (None, target_md)
            ]

            for iid in _filter_iid(pset, prefix):
                info = self._instrument_service.get_instrument(
                    pset.provider, iid
                )
                for target_md, source_md in items:
                    end = target_md.to_tf().begin_frame(now)
                    first_t = DataProvider.first_available_time(
                        info, source_md
                    )
                    if first_t >= end:
                        continue

                    min_year = max(
                        current_year - pset.bar_history_years + 1,
                        Year.from_time(first_t).value,
                    )
                    for y in _select_years(min_year, current_year, prefix):
                        result.append((info, source_md, target_md, y))

        return result


def _native_specs(
    pset: DataProviderSet,
    native_bars: list[MarketData],
    prefix: MarketDataKey | None,
) -> list[tuple[MarketData, int]]:
    items: list[tuple[MarketData, int]] = []
    if pset.bar_history_years > 0:
        items.extend(
            (md, pset.bar_history_years)
            for md in native_bars
            if prefix is None or prefix.md in (None, md)
        )
    if pset.tick_history_years > 0 and (
        prefix is None or prefix.md in (None, MarketData.TICK)
    ):
        items.append((MarketData.TICK, pset.tick_history_years))
    return items


def _select_years(
    min_year: int, current_year: int, prefix: MarketDataKey | None
) -> list[Year]:
    if prefix is not None and prefix.year is not None:
        if min_year <= prefix.year.value <= current_year:
            return [prefix.year]
        return []
    return [Year(y) for y in range(min_year, current_year + 1)]


def _filter_sets(
    manifest: DataToml, prefix: MarketDataKey | None
) -> list[DataProviderSet]:
    if prefix is None:
        return manifest.sets
    return [s for s in manifest.sets if s.provider is prefix.provider]


def _filter_iid(
    pset: DataProviderSet, prefix: MarketDataKey | None
) -> list[InstrumentId]:
    if prefix is None or prefix.iid is None:
        return pset.instruments
    return [iid for iid in pset.instruments if iid == prefix.iid]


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
    from avin.service.data.converter import DataConverter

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
