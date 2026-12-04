# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import pytest
from avin.domain.id import Id
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.time.time import Time


class TestFill:
    def test_init_and_val(self) -> None:
        t = Time.from_str("2026-01-15 10:30:00")
        oid = Id.new()
        fill = Fill.new(
            time=t,
            side=Side.BUY,
            price=Price(100.0),
            qty=Quantity(2.5),
            commission=Amount(0.25),
            order_id=oid,
            broker_id="exec-1",
        )

        assert fill.val == Amount(250.0)
        assert fill.commission == Amount(0.25)
        assert fill.side is Side.BUY
        assert fill.order_id == oid
        assert fill.broker_id == "exec-1"

    def test_zero_qty_raises_and_rebate_allowed(self) -> None:
        t = Time.from_str("2026-01-15 10:30:00")
        with pytest.raises(ValueError, match="Fill quantity must be"):
            Fill.new(
                time=t,
                side=Side.BUY,
                price=Price(50.0),
                qty=Quantity(0.0),
                commission=Amount(0.0),
                order_id=Id.new(),
                broker_id="exec-0",
            )

        rebate_fill = Fill.new(
            time=t,
            side=Side.SELL,
            price=Price(50.0),
            qty=Quantity(1.0),
            commission=Amount(-0.15),
            order_id=Id.new(),
            broker_id="exec-2",
        )
        assert rebate_fill.val == Amount(50.0)
        assert rebate_fill.commission == Amount(-0.15)

    def test_msgspec_roundtrip(self) -> None:
        original = Fill(
            time=Time.from_str("2026-01-15 10:30:00"),
            side=Side.BUY,
            price=Price(95000.0),
            qty=Quantity(0.5),
            commission=Amount(4.75),
            id=Id.new(),
            order_id=Id.new(),
            broker_id="exec-3",
        )
        encoded = msgspec.json.encode(original)
        decoded = msgspec.json.decode(encoded, type=Fill)
        assert decoded == original
