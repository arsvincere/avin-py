# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.account.position import Position
from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.money import Money
from avin.domain.order.order import AnyOrder


class Account(msgspec.Struct):
    name: str
    balances: dict[Currency, Money]
    positions: dict[InstrumentId, Position]
    orders: dict[Id, AnyOrder]
    id: Id
    ext_id: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Account name cannot be empty")

        if not self.ext_id.strip():
            raise ValueError("Account external id cannot be empty")

        for currency, money in self.balances.items():
            if money.currency is not currency:
                raise ValueError(
                    f"Balance key {currency} does not match {money.currency}"
                )

        for iid, pos in self.positions.items():
            if pos.iid != iid:
                raise ValueError(
                    f"Position key {iid} does not match {pos.iid}"
                )

        for order_id, order in self.orders.items():
            if order.id != order_id:
                raise ValueError(
                    f"Order key {order_id} does not match {order.id}"
                )

    def balance(self, currency: Currency) -> Money:
        return self.balances.get(currency, Money(Amount(0.0), currency))

    def position(self, iid: InstrumentId) -> Position | None:
        return self.positions.get(iid)

    def order(self, order_id: Id) -> AnyOrder | None:
        return self.orders.get(order_id)

    def set_balance(self, money: Money) -> None:
        self.balances[money.currency] = money

    def set_position(self, pos: Position) -> None:
        self.positions[pos.iid] = pos

    def remove_position(self, iid: InstrumentId) -> None:
        self.positions.pop(iid, None)

    def set_order(self, order: AnyOrder) -> None:
        self.orders[order.id] = order

    def remove_order(self, order_id: Id) -> None:
        self.orders.pop(order_id, None)

    @classmethod
    def new(cls, name: str, ext_id: str) -> Account:
        return cls(
            name=name,
            balances={},
            positions={},
            orders={},
            id=Id.new(),
            ext_id=ext_id,
        )
