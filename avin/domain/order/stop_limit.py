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


class StopLimitOrder(
    BaseOrder,
    msgspec.Struct,
    tag=OrderKind.STOP_LIMIT.value,
    tag_field="kind",
):
    id: Id
    iid: InstrumentId
    side: Side
    qty: Quantity
    stop_price: Price
    exec_price: Price
    reduce_only: bool
    tif: TimeInForce
    fills: list[Fill]
    ext_id: str | None
    status: OrderStatus

    def __str__(self) -> str:
        val = Amount(self.exec_price.value * self.qty.value)
        return (
            f"{self.kind} [{self.status}] {self.side} {self.iid.ticker} "
            f"{self.stop_price} -> {self.exec_price} * {self.qty} = {val}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.STOP_LIMIT

    def amend(
        self,
        *,
        qty: Quantity | None = None,
        stop_price: Price | None = None,
        exec_price: Price | None = None,
    ) -> None:
        if qty is None and stop_price is None and exec_price is None:
            raise ValueError(
                "StopLimitOrder.amend requires qty, stop_price, or exec_price"
            )

        self._amend_qty(qty)
        if stop_price is not None:
            self.stop_price = stop_price
        if exec_price is not None:
            self.exec_price = exec_price
