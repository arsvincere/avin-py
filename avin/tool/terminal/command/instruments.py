# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.command.order import OrderCommand
from avin.domain.command.position import AccountCommand
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.timeframe import TimeFrame


class SelectWatchlist(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Watchlist name cannot be empty")


class SelectInstrument(msgspec.Struct, frozen=True):
    iid: InstrumentId


class SelectTimeFrame(msgspec.Struct, frozen=True):
    tf: TimeFrame


class BackFillBars(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame
    bars_count: int

    def __post_init__(self) -> None:
        if self.bars_count <= 0:
            raise ValueError(
                f"Bars count must be positive, got {self.bars_count}"
            )


type TerminalCommand = (
    SelectWatchlist
    | SelectInstrument
    | SelectTimeFrame
    | BackFillBars
    | OrderCommand
    | AccountCommand
)
