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
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.base_order import BaseOrder
from avin.domain.order.fill import Fill
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.order_status import OrderStatus


class MarketOrder(
    BaseOrder, msgspec.Struct, tag=OrderKind.MARKET.value, tag_field="kind"
):
    id: Id
    iid: InstrumentId
    side: Side
    qty: Quantity
    reduce_only: bool
    fills: list[Fill]
    broker_id: str | None
    status: OrderStatus

    def __str__(self) -> str:
        if self.avg_price is None:
            return (
                f"{self.kind} [{self.status}] {self.side} "
                f"{self.iid.ticker} {self.qty}"
            )
        return (
            f"{self.kind} [{self.status}] {self.side} {self.iid.ticker} "
            f"{self.avg_price} * {self.qty} = {self.val}"
        )

    @property
    def kind(self) -> OrderKind:
        return OrderKind.MARKET
