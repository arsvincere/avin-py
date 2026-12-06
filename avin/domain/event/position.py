# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.account.position import Position
from avin.domain.instrument.instrument_id import InstrumentId


class PositionOpened(msgspec.Struct, frozen=True):
    position: Position


class PositionUpdated(msgspec.Struct, frozen=True):
    position: Position


class PositionClosed(msgspec.Struct, frozen=True):
    iid: InstrumentId


type PositionEvent = PositionOpened | PositionUpdated | PositionClosed
