# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec


class SelectAccount(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Account name cannot be empty")


class SyncAccount(msgspec.Struct, frozen=True):
    pass


class SyncBalances(msgspec.Struct, frozen=True):
    pass


class SyncOrders(msgspec.Struct, frozen=True):
    pass


class SyncPositions(msgspec.Struct, frozen=True):
    pass


type AccountCommand = (
    SelectAccount | SyncAccount | SyncBalances | SyncOrders | SyncPositions
)
