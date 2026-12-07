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


class SubscribeBars(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[InstrumentId, TimeFrame]:
        return (self.iid, self.tf)


class UnsubscribeBars(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame

    def key(self) -> tuple[InstrumentId, TimeFrame]:
        return (self.iid, self.tf)


class SubscribeTicks(msgspec.Struct, frozen=True):
    iid: InstrumentId


class UnsubscribeTicks(msgspec.Struct, frozen=True):
    iid: InstrumentId


class SubscribeBook(msgspec.Struct, frozen=True):
    iid: InstrumentId
    depth: int

    def __post_init__(self) -> None:
        if self.depth <= 0:
            raise ValueError(f"Book depth must be positive, got {self.depth}")


class UnsubscribeBook(msgspec.Struct, frozen=True):
    iid: InstrumentId


type MarketCommand = (
    SubscribeBars
    | UnsubscribeBars
    | SubscribeTicks
    | UnsubscribeTicks
    | SubscribeBook
    | UnsubscribeBook
)
