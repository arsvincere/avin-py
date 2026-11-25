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
from avin.service.format import Align, format_int, format_table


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
