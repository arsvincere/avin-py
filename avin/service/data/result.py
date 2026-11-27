# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.service.format import Align, format_int, format_table
from avin.storage.market_data_key import MarketDataKey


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
