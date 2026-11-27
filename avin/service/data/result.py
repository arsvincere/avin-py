# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.year import Year
from avin.service.format import (
    Align,
    format_int,
    format_size,
    format_table,
    format_years,
)
from avin.storage.market_data_key import MarketDataKey


@dataclass(frozen=True, slots=True)
class DataInfoResult:
    items: tuple[tuple[MarketDataKey, int], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple):
            raise TypeError(
                f"Expected tuple for 'items', got {type(self.items).__name__}"
            )

        for key, size in self.items:
            if not isinstance(key, MarketDataKey):
                raise TypeError(
                    f"Expected MarketDataKey, got {type(key).__name__}"
                )
            if not key.is_file:
                raise ValueError(f"Expected file MarketDataKey, got '{key}'")

            if isinstance(size, bool) or not isinstance(size, int):
                raise TypeError(
                    f"Expected int for 'size', got {type(size).__name__}"
                )
            if size < 0:
                raise ValueError(f"'size' must be >= 0, got {size}")

    @property
    def is_empty(self) -> bool:
        return not self.items

    @property
    def total_files(self) -> int:
        return len(self.items)

    @property
    def total_size(self) -> int:
        return sum(size for _, size in self.items)

    def report(self) -> str:
        if self.is_empty:
            return "No market data found."

        grouped: dict[
            tuple[DataProvider, InstrumentId, MarketData],
            list[tuple[Year, int]],
        ] = {}
        for key, size in self.items:
            assert key.iid is not None
            assert key.md is not None
            assert key.year is not None
            group_key = (key.provider, key.iid, key.md)
            grouped.setdefault(group_key, []).append((key.year, size))

        headers = ("Provider", "Instrument", "Data", "Years", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows: list[tuple[str, str, str, str, str]] = []
        for (provider, iid, md), entries in grouped.items():
            years = [y.value for y, _ in entries]
            group_size = sum(s for _, s in entries)
            rows.append(
                (
                    str(provider),
                    str(iid),
                    str(md),
                    format_years(years),
                    format_size(group_size),
                )
            )

        summary = (
            "Total:",
            f"{format_int(self.total_files)} files "
            f"({format_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class DataDownloadResult:
    instrument: InstrumentInfo
    md: MarketData
    packs: tuple[BarPack, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.instrument, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, "
                f"got {type(self.instrument).__name__}"
            )
        if not isinstance(self.md, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(self.md).__name__}"
            )
        if not isinstance(self.packs, tuple):
            raise TypeError(
                f"Expected tuple for 'packs', got {type(self.packs).__name__}"
            )

        for pack in self.packs:
            if not isinstance(pack, BarPack):
                raise TypeError(
                    f"Expected BarPack in 'packs', got {type(pack).__name__}"
                )
            if pack.instrument != self.instrument:
                raise ValueError(
                    f"Pack instrument mismatch: expected {self.instrument}, "
                    f"got {pack.instrument}"
                )

    @property
    def is_empty(self) -> bool:
        return not self.packs

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        if self.is_empty:
            return (
                f"No {self.md} data found for "
                f"{self.instrument.iid} ({self.instrument.provider})."
            )

        headers = ("Year", "MarketData", "Bars")
        aligns: tuple[Align, ...] = ("left", "left", "right")
        rows = [
            (
                str(pack.year),
                str(self.md),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = ("Total downloaded:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class DataConvertResult:
    instrument: InstrumentInfo
    source: MarketData
    target: MarketData
    packs: tuple[BarPack, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.instrument, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, "
                f"got {type(self.instrument).__name__}"
            )
        if not isinstance(self.source, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(self.source).__name__}"
            )
        if not isinstance(self.target, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(self.target).__name__}"
            )
        if not isinstance(self.packs, tuple):
            raise TypeError(
                f"Expected tuple for 'packs', got {type(self.packs).__name__}"
            )

        for pack in self.packs:
            if not isinstance(pack, BarPack):
                raise TypeError(
                    f"Expected BarPack in 'packs', got {type(pack).__name__}"
                )
            if pack.instrument != self.instrument:
                raise ValueError(
                    f"Pack instrument mismatch: expected {self.instrument}, "
                    f"got {pack.instrument}"
                )

    @property
    def is_empty(self) -> bool:
        return not self.packs

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        if self.is_empty:
            return (
                f"No {self.source} data found to convert for "
                f"{self.instrument.iid} ({self.instrument.provider})."
            )

        headers = ("Year", "Source", "Target", "Bars")
        aligns: tuple[Align, ...] = ("left", "left", "left", "right")
        rows = [
            (
                str(pack.year),
                str(self.source),
                str(self.target),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = ("Total converted:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class DataUpdateResult:
    packs: tuple[BarPack, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.packs, tuple):
            raise TypeError(
                f"Expected tuple for 'packs', got {type(self.packs).__name__}"
            )

        for pack in self.packs:
            if not isinstance(pack, BarPack):
                raise TypeError(
                    f"Expected BarPack in 'packs', got {type(pack).__name__}"
                )

    @property
    def is_empty(self) -> bool:
        return not self.packs

    @property
    def instruments_count(self) -> int:
        return len(
            {(p.instrument.provider, p.instrument.iid) for p in self.packs}
        )

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        if self.is_empty:
            return "All market data is up to date."

        headers = ("Provider", "Instrument", "Data", "Year", "Bars")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows = [
            (
                str(pack.instrument.provider),
                str(pack.instrument.iid),
                str(pack.tf),
                str(pack.year),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = (
            "Total updated:",
            f"{format_int(self.instruments_count)} instruments "
            f"({format_int(self.total)} bars)",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class DataPruneResult:
    removed: tuple[tuple[MarketDataKey, int], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.removed, tuple):
            raise TypeError(
                f"Expected tuple for 'removed', "
                f"got {type(self.removed).__name__}"
            )

        for key, size in self.removed:
            if not isinstance(key, MarketDataKey):
                raise TypeError(
                    f"Expected MarketDataKey, got {type(key).__name__}"
                )
            if not key.is_file:
                raise ValueError(f"Expected file MarketDataKey, got '{key}'")

            if isinstance(size, bool) or not isinstance(size, int):
                raise TypeError(
                    f"Expected int for 'size', got {type(size).__name__}"
                )
            if size < 0:
                raise ValueError(f"'size' must be >= 0, got {size}")

    @property
    def is_empty(self) -> bool:
        return not self.removed

    @property
    def total_files(self) -> int:
        return len(self.removed)

    @property
    def total_size(self) -> int:
        return sum(size for _, size in self.removed)

    def report(self) -> str:
        if self.is_empty:
            return "Nothing to prune."

        grouped: dict[
            tuple[DataProvider, InstrumentId, MarketData],
            list[tuple[Year, int]],
        ] = {}
        for key, size in self.removed:
            assert key.iid is not None
            assert key.md is not None
            assert key.year is not None
            group_key = (key.provider, key.iid, key.md)
            grouped.setdefault(group_key, []).append((key.year, size))

        headers = ("Provider", "Instrument", "Data", "Years", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "left", "right")
        rows: list[tuple[str, str, str, str, str]] = []
        for (provider, iid, md), entries in grouped.items():
            years = [y.value for y, _ in entries]
            group_size = sum(s for _, s in entries)
            rows.append(
                (
                    str(provider),
                    str(iid),
                    str(md),
                    format_years(years),
                    format_size(group_size),
                )
            )

        summary = (
            "Total removed:",
            f"{format_int(self.total_files)} files "
            f"({format_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class DataDeleteResult:
    key: MarketDataKey
    deleted: bool

    def __post_init__(self) -> None:
        if not isinstance(self.key, MarketDataKey):
            raise TypeError(
                f"Expected MarketDataKey, got {type(self.key).__name__}"
            )
        if not isinstance(self.deleted, bool):
            raise TypeError(
                f"Expected bool for 'deleted', "
                f"got {type(self.deleted).__name__}"
            )

    def report(self) -> str:
        if self.deleted:
            return f"Deleted market data: {self.key}"

        return f"No market data found: {self.key}"


@dataclass(frozen=True, slots=True)
class DataSyncResult:
    pruned: tuple[MarketDataKey, ...]
    downloaded: tuple[MarketDataKey, ...]
    updated: tuple[MarketDataKey, ...]
    resampled: tuple[MarketDataKey, ...]
    is_status: bool = False

    def __post_init__(self) -> None:
        for name, keys in (
            ("pruned", self.pruned),
            ("downloaded", self.downloaded),
            ("updated", self.updated),
            ("resampled", self.resampled),
        ):
            _check_file_keys(keys, name)

        if not isinstance(self.is_status, bool):
            raise TypeError(
                f"Expected bool for 'is_status', "
                f"got {type(self.is_status).__name__}"
            )

    @property
    def is_empty(self) -> bool:
        return not (
            self.pruned or self.downloaded or self.updated or self.resampled
        )

    @property
    def total(self) -> int:
        return (
            len(self.pruned)
            + len(self.downloaded)
            + len(self.updated)
            + len(self.resampled)
        )

    def report(self) -> str:
        if self.is_empty:
            return "Everything is up to date."

        labels = (
            (
                ("To prune", self.pruned),
                ("To download", self.downloaded),
                ("To update", self.updated),
                ("To resample", self.resampled),
            )
            if self.is_status
            else (
                ("Pruned", self.pruned),
                ("Downloaded", self.downloaded),
                ("Updated", self.updated),
                ("Resampled", self.resampled),
            )
        )

        headers = ("Action", "Files")
        aligns: tuple[Align, ...] = ("left", "right")
        rows = [
            (label, format_int(len(keys))) for label, keys in labels if keys
        ]
        summary_label = (
            "Total planned:" if self.is_status else "Total synced:"
        )
        summary = (summary_label, f"{format_int(self.total)}")

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


def _check_file_keys(keys: object, name: str) -> None:
    if not isinstance(keys, tuple):
        raise TypeError(
            f"Expected tuple for '{name}', got {type(keys).__name__}"
        )

    for key in keys:
        if not isinstance(key, MarketDataKey):
            raise TypeError(
                f"Expected MarketDataKey in '{name}', "
                f"got {type(key).__name__}"
            )
        if not key.is_file:
            raise ValueError(
                f"Expected file MarketDataKey in '{name}', got '{key}'"
            )
