# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.order import Order
from avin.domain.order.order_status import OrderStatus
from avin.domain.time.time import Time


def _iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.SPOT, Ticker("BTCUSDT"))


class TestBaseOrder:
    def test_zero_or_negative_qty_raises(self) -> None:
        with pytest.raises(ValueError, match="Order quantity must be"):
            Order.market(_iid(), Side.BUY, Quantity(0.0))

    def test_post_and_status_flags(self) -> None:
        order = Order.limit(_iid(), Side.BUY, Quantity(2.0), Price(100.0))
        assert order.status is OrderStatus.NEW
        assert order.is_open is True
        assert order.is_closed is False
        assert order.filled_qty == Quantity(0.0)
        assert order.leaves_qty == Quantity(2.0)
        assert order.avg_price is None
        assert order.commission == Amount(0.0)
        assert order.val == Amount(0.0)

        with pytest.raises(ValueError, match="Broker ID cannot be empty"):
            order.post("")

        order.post("brk-123")
        assert order.status is OrderStatus.POSTED
        assert order.broker_id == "brk-123"
        assert order.is_open is True

    def test_partial_and_full_fills(self) -> None:
        order = Order.limit(_iid(), Side.BUY, Quantity(10.0), Price(100.0))
        order.post("brk-1")
        t = Time.from_str("2026-01-15 12:00:00")

        f1 = Fill.new(
            t,
            Side.BUY,
            Price(100.0),
            Quantity(4.0),
            Amount(0.4),
            order.id,
            "f-1",
        )
        order.apply_fill(f1)
        assert order.status is OrderStatus.PARTIAL
        assert order.filled_qty == Quantity(4.0)
        assert order.leaves_qty == Quantity(6.0)
        assert order.avg_price == Price(100.0)
        assert order.commission == Amount(0.4)
        assert order.val == Amount(400.0)

        f2 = Fill.new(
            t,
            Side.BUY,
            Price(110.0),
            Quantity(6.0),
            Amount(0.6),
            order.id,
            "f-2",
        )
        order.apply_fill(f2)
        assert order.status is OrderStatus.FILLED
        assert order.is_closed is True
        assert order.filled_qty == Quantity(10.0)
        assert order.leaves_qty == Quantity(0.0)
        assert order.avg_price == Price(106.0)
        assert order.commission == Amount(1.0)
        assert order.val == Amount(1060.0)

    def test_fill_validation_errors(self) -> None:
        order = Order.market(_iid(), Side.SELL, Quantity(5.0))
        t = Time.from_str("2026-01-15 12:00:00")

        overfill = Fill.new(
            t,
            Side.SELL,
            Price(50.0),
            Quantity(6.0),
            Amount(0.0),
            order.id,
            "f-1",
        )
        with pytest.raises(ValueError, match="exceeds order quantity"):
            order.apply_fill(overfill)

        order.cancel()
        assert order.status is OrderStatus.CANCELED
        assert order.leaves_qty == Quantity(0.0)

        late_fill = Fill.new(
            t,
            Side.SELL,
            Price(50.0),
            Quantity(1.0),
            Amount(0.0),
            order.id,
            "f-2",
        )
        with pytest.raises(ValueError, match="Cannot apply fill"):
            order.apply_fill(late_fill)

    def test_reject_and_invalid_transitions(self) -> None:
        order = Order.market(_iid(), Side.BUY, Quantity(1.0))
        order.reject()
        assert order.status is OrderStatus.REJECTED
        assert order.is_closed is True

        with pytest.raises(ValueError, match="Cannot change order status"):
            order.cancel()
