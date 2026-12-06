# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId


class SelectWatchlist(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Watchlist name cannot be empty")


class SelectInstrument(msgspec.Struct, frozen=True):
    iid: InstrumentId


type InstrumentCommand = SelectWatchlist | SelectInstrument
