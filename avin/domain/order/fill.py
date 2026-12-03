# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.amount import Amount
from avin.domain.id import Id
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time


class Fill(msgspec.Struct, frozen=True):
    id: Id
    time: Time
    price: Price
    qty: Quantity
    commission: Amount = Amount(0.0)

    @property
    def val(self) -> Amount:
        return Amount(self.price.value * self.qty.value)
