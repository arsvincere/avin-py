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


class UnsubscribeBars(msgspec.Struct, frozen=True):
    iid: InstrumentId
    tf: TimeFrame


class SubscribeTicks(msgspec.Struct, frozen=True):
    iid: InstrumentId


class UnsubscribeTicks(msgspec.Struct, frozen=True):
    iid: InstrumentId


class SubscribeBook(msgspec.Struct, frozen=True):
    iid: InstrumentId
    depth: int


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
