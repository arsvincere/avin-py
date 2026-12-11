# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder


class AccountState:
    def __init__(self, account: Account | None) -> None:
        self._account = account

    @property
    def current(self) -> Account | None:
        return self._account

    def require(self) -> Account:
        if self._account is None:
            raise RuntimeError("Active account is not set")

        return self._account

    def set(self, account: Account | None) -> None:
        self._account = account

    def clear(self) -> None:
        self._account = None

    def balance(self, currency: Currency) -> Money:
        if self._account is None:
            return Money(Amount(0.0), currency)

        return self._account.balance(currency)

    def balances(self) -> tuple[Money, ...]:
        if self._account is None:
            return ()

        return tuple(self._account.balances.values())

    def position(self, iid: InstrumentId) -> Position | None:
        if self._account is None:
            return None

        return self._account.position(iid)

    def positions(self) -> tuple[Position, ...]:
        if self._account is None:
            return ()

        return tuple(self._account.positions.values())

    def order(self, order_id: Id) -> AnyOrder | None:
        if self._account is None:
            return None

        return self._account.order(order_id)

    def orders(self) -> tuple[AnyOrder, ...]:
        if self._account is None:
            return ()

        return tuple(self._account.orders.values())

    def orders_for(self, iid: InstrumentId) -> tuple[AnyOrder, ...]:
        if self._account is None:
            return ()

        return tuple(
            order
            for order in self._account.orders.values()
            if order.iid == iid
        )
