# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.core.math import FLOAT_TOLERANCE
from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.order_status import OrderStatus


class BaseOrder:
    id: Id
    iid: InstrumentId
    side: Side
    qty: Quantity
    reduce_only: bool
    fills: list[Fill]
    ext_id: str | None
    status: OrderStatus

    def __post_init__(self) -> None:
        if self.qty.value <= FLOAT_TOLERANCE:
            raise ValueError(
                f"Order quantity must be positive, got {self.qty.value}"
            )

    @property
    def is_open(self) -> bool:
        return self.status.is_open

    @property
    def is_closed(self) -> bool:
        return self.status.is_closed

    @property
    def filled_qty(self) -> Quantity:
        total = sum(f.qty.value for f in self.fills)
        return Quantity(total)

    @property
    def leaves_qty(self) -> Quantity:
        if self.status.is_closed:
            return Quantity(0.0)
        filled = self.filled_qty.value
        return Quantity(max(0.0, self.qty.value - filled))

    @property
    def avg_price(self) -> Price | None:
        qty = self.filled_qty
        if qty.is_zero:
            return None

        return Price(self.val.value / qty.value)

    @property
    def commission(self) -> Amount:
        total = sum(f.commission.value for f in self.fills)
        return Amount(total)

    @property
    def val(self) -> Amount:
        total = sum(f.val.value for f in self.fills)
        return Amount(total)

    def post(self, ext_id: str) -> None:
        if not ext_id:
            raise ValueError("External ID cannot be empty")
        self.ext_id = ext_id
        self._set_status(OrderStatus.POSTED)

    def apply_fill(self, fill: Fill) -> None:
        if self.status.is_closed:
            raise ValueError(
                f"Cannot apply fill to closed order in status {self.status}"
            )

        new_filled = self.filled_qty.value + fill.qty.value
        if new_filled > self.qty.value + FLOAT_TOLERANCE:
            raise ValueError(
                f"Filled quantity {new_filled} exceeds order quantity "
                f"{self.qty.value}"
            )

        self.fills.append(fill)
        target = (
            OrderStatus.FILLED
            if new_filled >= self.qty.value - FLOAT_TOLERANCE
            else OrderStatus.PARTIAL
        )
        self._set_status(target)

    def cancel(self) -> None:
        self._set_status(OrderStatus.CANCELED)

    def reject(self) -> None:
        self._set_status(OrderStatus.REJECTED)

    def _amend_qty(self, qty: Quantity | None) -> None:
        if not self.status.is_open:
            raise ValueError(
                f"Cannot amend closed order in status {self.status}"
            )

        if qty is None:
            return

        filled = self.filled_qty.value
        if qty.value <= filled + FLOAT_TOLERANCE:
            raise ValueError(
                f"Amended quantity {qty.value} must exceed filled quantity "
                f"{filled}"
            )

        self.qty = qty

    def _set_status(self, target: OrderStatus) -> None:
        if not self.status.can_set(target):
            raise ValueError(
                f"Cannot change order status from {self.status} to {target}"
            )
        self.status = target
