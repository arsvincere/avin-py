# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.time_in_force import TimeInForce


def _iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.SPOT, Ticker("BTCUSDT"))


class TestLimitOrder:
    def test_kind_and_str(self) -> None:
        order = Order.limit(
            _iid(),
            Side.BUY,
            Quantity(0.5),
            Price(95000.0),
            reduce_only=True,
            tif=TimeInForce.POST_ONLY,
        )
        assert isinstance(order, LimitOrder)
        assert order.kind is OrderKind.LIMIT
        assert order.tif is TimeInForce.POST_ONLY
        assert order.reduce_only is True
        assert str(order) == "Limit [new] Buy BTCUSDT 95000.0 * 0.5 = 47500.0"

    def test_msgspec_union_roundtrip(self) -> None:
        order = Order.limit(_iid(), Side.SELL, Quantity(2.0), Price(100000.0))
        encoded = msgspec.json.encode(order)
        decoded = msgspec.json.decode(encoded, type=AnyOrder)

        assert isinstance(decoded, LimitOrder)
        assert decoded == order
