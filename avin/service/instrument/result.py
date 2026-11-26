# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.service.format import Align, format_int, format_size, format_table
from avin.storage.instrument_key import InstrumentKey


@dataclass(frozen=True, slots=True)
class InstrumentCacheResult:
    provider: DataProvider
    packs: tuple[InstrumentPack, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        if not isinstance(self.packs, tuple):
            raise TypeError(
                f"Expected tuple for 'packs', got {type(self.packs).__name__}"
            )

        if not self.packs:
            raise ValueError(
                f"InstrumentCacheResult [{self.provider}] "
                "packs cannot be empty"
            )

        for pack in self.packs:
            if not isinstance(pack, InstrumentPack):
                raise TypeError(
                    f"Expected InstrumentPack in 'packs', "
                    f"got {type(pack).__name__}"
                )
            if pack.provider is not self.provider:
                raise ValueError(
                    f"Pack provider mismatch: expected {self.provider}, "
                    f"got {pack.provider}"
                )

    @property
    def total(self) -> int:
        return sum(len(pack) for pack in self.packs)

    def report(self) -> str:
        headers = ("Exchange", "Category", "Instruments")
        aligns: tuple[Align, ...] = ("left", "left", "right")
        rows = [
            (
                str(pack.exchange),
                str(pack.category),
                format_int(len(pack)),
            )
            for pack in self.packs
        ]
        summary = ("Total cached:", format_int(self.total))

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class InstrumentInfoResult:
    items: tuple[tuple[InstrumentKey, int, int], ...]

    def __post_init__(self) -> None:
        if not isinstance(self.items, tuple):
            raise TypeError(
                f"Expected tuple for 'items', got {type(self.items).__name__}"
            )

        for key, count, size in self.items:
            if not isinstance(key, InstrumentKey):
                raise TypeError(
                    f"Expected InstrumentKey, got {type(key).__name__}"
                )
            if not key.is_file:
                raise ValueError(f"Expected file InstrumentKey, got '{key}'")

            if isinstance(count, bool) or not isinstance(count, int):
                raise TypeError(
                    f"Expected int for 'count', got {type(count).__name__}"
                )
            if count <= 0:
                raise ValueError(f"'count' must be > 0, got {count}")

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
    def total_count(self) -> int:
        return sum(count for _, count, _ in self.items)

    @property
    def total_size(self) -> int:
        return sum(size for _, _, size in self.items)

    def report(self) -> str:
        if self.is_empty:
            return "No cached instruments found."

        headers = ("Provider", "Exchange", "Category", "Instruments", "Size")
        aligns: tuple[Align, ...] = ("left", "left", "left", "right", "right")
        rows = [
            (
                str(key.provider),
                str(key.exchange),
                str(key.category),
                format_int(count),
                format_size(size),
            )
            for key, count, size in self.items
        ]
        summary = (
            "Total:",
            f"{format_int(self.total_count)} "
            f"({format_size(self.total_size)})",
        )

        return format_table(
            headers,
            rows,
            alignments=aligns,
            summary=summary,
        )


@dataclass(frozen=True, slots=True)
class InstrumentPruneResult:
    removed: tuple[DataProvider, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.removed, tuple):
            raise TypeError(
                f"Expected tuple for 'removed', "
                f"got {type(self.removed).__name__}"
            )

        for provider in self.removed:
            if not isinstance(provider, DataProvider):
                raise TypeError(
                    f"Expected DataProvider in 'removed', "
                    f"got {type(provider).__name__}"
                )

    @property
    def is_empty(self) -> bool:
        return not self.removed

    def report(self) -> str:
        if self.is_empty:
            return "Nothing to prune."

        names = ", ".join(str(p) for p in self.removed)
        return f"Pruned cached instruments for: {names}."


@dataclass(frozen=True, slots=True)
class InstrumentDeleteResult:
    provider: DataProvider
    deleted: bool

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        if not isinstance(self.deleted, bool):
            raise TypeError(
                f"Expected bool for 'deleted', "
                f"got {type(self.deleted).__name__}"
            )

    def report(self) -> str:
        if self.deleted:
            return f"Deleted cached instruments for {self.provider}."
        return f"No cached instruments found for {self.provider}."
