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
from avin.domain.time.time import Time


class Fill(msgspec.Struct, frozen=True):
    id: Id
    time: Time
    price: Price
    qty: Quantity
    commission: Amount

    @property
    def val(self) -> Amount:
        return Amount(self.price.value * self.qty.value)

    @classmethod
    def new(
        cls,
        time: Time,
        price: Price,
        qty: Quantity,
        commission: Amount,
    ) -> Fill:
        return cls(Id.new(), time, price, qty, commission)
