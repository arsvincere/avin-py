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
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder


class AccountChanged(msgspec.Struct, frozen=True):
    account: Account


class AccountSynced(msgspec.Struct, frozen=True):
    account: Account


class BalancesSynced(msgspec.Struct, frozen=True):
    balances: list[Money]


class OrdersSynced(msgspec.Struct, frozen=True):
    orders: list[AnyOrder]


class PositionsSynced(msgspec.Struct, frozen=True):
    positions: list[Position]


type AccountEvent = (
    AccountChanged
    | AccountSynced
    | BalancesSynced
    | OrdersSynced
    | PositionsSynced
)
