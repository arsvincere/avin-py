# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.id import Id
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.time.time import Time
from avin.math import FLOAT_TOLERANCE


class Fill(msgspec.Struct, frozen=True):
    time: Time
    side: Side
    price: Price
    qty: Quantity
    commission: Amount
    id: Id
    order_id: Id
    broker_id: str

    def __post_init__(self) -> None:
        if self.qty.value <= FLOAT_TOLERANCE:
            raise ValueError(
                f"Fill quantity must be positive, got {self.qty.value}"
            )

    @property
    def val(self) -> Amount:
        return Amount(self.price.value * self.qty.value)

    @classmethod
    def new(
        cls,
        time: Time,
        side: Side,
        price: Price,
        qty: Quantity,
        commission: Amount,
        order_id: Id,
        broker_id: str,
    ) -> Fill:
        return cls(
            time=time,
            side=side,
            price=price,
            qty=qty,
            commission=commission,
            id=Id.new(),
            order_id=order_id,
            broker_id=broker_id,
        )
