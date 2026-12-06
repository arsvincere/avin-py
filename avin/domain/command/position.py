# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.instrument.instrument_id import InstrumentId


class ClosePosition(msgspec.Struct, frozen=True):
    iid: InstrumentId


class CloseAllPositions(msgspec.Struct, frozen=True):
    pass


type PositionCommand = ClosePosition | CloseAllPositions
