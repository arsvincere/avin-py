# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.timeframe import TimeFrame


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


type ChartCommand = SelectTimeFrame | BackFillBars
