# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.core.math import FLOAT_TOLERANCE, is_zero
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.fill import Fill


class Position(msgspec.Struct, frozen=True):
    iid: InstrumentId
    dir: Direction
    qty: Quantity
    avg_price: Price

    def __post_init__(self) -> None:
        if self.qty.value <= FLOAT_TOLERANCE:
            raise ValueError(
                f"Position quantity must be positive, got {self.qty.value}"
            )

    @property
    def val(self) -> Amount:
        return Amount(self.qty.value * self.avg_price.value)

    def unrealized_pnl(self, price: Price) -> Amount:
        diff = (price.value - self.avg_price.value) * self.dir
        return Amount(diff * self.qty.value)

    def pnl_percent(self, price: Price) -> float:
        entry_val = self.val.value
        if is_zero(entry_val):
            return 0.0

        return (self.unrealized_pnl(price).value / entry_val) * 100.0

    def apply_fill(self, fill: Fill) -> Position | None:
        if fill.side is self.dir.entry_side:
            new_qty = self.qty.value + fill.qty.value
            new_val = self.val.value + fill.val.value
            return Position(
                iid=self.iid,
                dir=self.dir,
                qty=Quantity(new_qty),
                avg_price=Price(new_val / new_qty),
            )

        diff = self.qty.value - fill.qty.value
        if is_zero(diff):
            return None

        if diff > 0.0:
            return Position(
                iid=self.iid,
                dir=self.dir,
                qty=Quantity(diff),
                avg_price=self.avg_price,
            )

        return Position(
            iid=self.iid,
            dir=self.dir.opposite,
            qty=Quantity(-diff),
            avg_price=fill.price,
        )

    @classmethod
    def from_fill(cls, iid: InstrumentId, fill: Fill) -> Position:
        return cls(
            iid=iid,
            dir=Direction.from_side(fill.side),
            qty=fill.qty,
            avg_price=fill.price,
        )
