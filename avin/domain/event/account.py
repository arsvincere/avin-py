# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.instrument.instrument_id import InstrumentId


class PositionOpened(msgspec.Struct, frozen=True):
    position: Position


class PositionUpdated(msgspec.Struct, frozen=True):
    position: Position


class PositionClosed(msgspec.Struct, frozen=True):
    iid: InstrumentId


class AccountSynced(msgspec.Struct, frozen=True):
    account: Account


type AccountEvent = (
    AccountSynced | PositionOpened | PositionUpdated | PositionClosed
)
