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
from avin.domain.order.fill import Fill
from avin.domain.time.time import Time


class TestFill:
    def test_init_and_val(self) -> None:
        fill = Fill(
            id=Id.new(),
            time=Time.from_str("2026-01-15 10:30:00"),
            price=Price(100.0),
            qty=Quantity(2.5),
            commission=Amount(0.25),
        )

        assert fill.val == Amount(250.0)
        assert fill.commission == Amount(0.25)

    def test_default_commission_and_rebate(self) -> None:
        t = Time.from_str("2026-01-15 10:30:00")
        default_fill = Fill(
            id=Id.new(),
            time=t,
            price=Price(50.0),
            qty=Quantity(1.0),
            commission=Amount(0.0),
        )
        assert default_fill.commission == Amount(0.0)

        rebate_fill = Fill(
            id=Id.new(),
            time=t,
            price=Price(50.0),
            qty=Quantity(0.0),
            commission=Amount(-0.15),
        )
        assert rebate_fill.val == Amount(0.0)
        assert rebate_fill.commission == Amount(-0.15)

    def test_msgspec_roundtrip(self) -> None:
        original = Fill(
            id=Id.new(),
            time=Time.from_str("2026-01-15 10:30:00"),
            price=Price(95000.0),
            qty=Quantity(0.5),
            commission=Amount(4.75),
        )
        encoded = msgspec.json.encode(original)
        decoded = msgspec.json.decode(encoded, type=Fill)
        assert decoded == original
