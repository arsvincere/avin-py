# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec


class SyncAccount(msgspec.Struct, frozen=True):
    pass


class SyncBalances(msgspec.Struct, frozen=True):
    pass


class SyncOrders(msgspec.Struct, frozen=True):
    pass


class SyncPositions(msgspec.Struct, frozen=True):
    pass


type AccountCommand = SyncAccount | SyncBalances | SyncOrders | SyncPositions
