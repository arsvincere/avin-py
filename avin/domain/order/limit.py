# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.base_order import BaseOrder
from avin.domain.order.fill import Fill
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.time_in_force import TimeInForce


class LimitOrder(
    BaseOrder, msgspec.Struct, tag=OrderKind.LIMIT.value, tag_field="kind"
):
    id: Id
    iid: InstrumentId
    side: Side
    qty: Quantity
    price: Price
    reduce_only: bool
    tif: TimeInForce
    fills: list[Fill]
    ext_id: str | None
    status: OrderStatus

    def __str__(self) -> str:
        val = Amount(self.price.value * self.qty.value)
        return (
            f"{self.kind} [{self.status}] {self.side} {self.iid.ticker} "
            f"{self.price} * {self.qty} = {val}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.LIMIT

    def amend(
        self,
        *,
        qty: Quantity | None = None,
        price: Price | None = None,
    ) -> None:
        if qty is None and price is None:
            raise ValueError("LimitOrder.amend requires qty or price")

        self._amend_qty(qty)
        if price is not None:
            self.price = price
