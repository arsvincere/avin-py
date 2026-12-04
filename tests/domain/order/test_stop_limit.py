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
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.order_kind import OrderKind
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce


def _iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT"))


class TestStopLimitOrder:
    def test_kind_and_str(self) -> None:
        order = Order.stop_limit(
            _iid(),
            Side.SELL,
            Quantity(0.5),
            Price(92000.0),
            Price(91900.0),
            reduce_only=True,
            tif=TimeInForce.IOC,
        )
        assert isinstance(order, StopLimitOrder)
        assert order.kind is OrderKind.STOP_LIMIT
        assert order.tif is TimeInForce.IOC
        assert order.reduce_only is True
        assert str(order) == (
            "StopLimit [new] Sell BTCUSDT 92000.0 -> 91900.0 * 0.5 = 45950.0"
        )

    def test_msgspec_union_roundtrip(self) -> None:
        order = Order.stop_limit(
            _iid(), Side.BUY, Quantity(1.0), Price(96000.0), Price(96100.0)
        )
        encoded = msgspec.json.encode(order)
        decoded = msgspec.json.decode(encoded, type=AnyOrder)

        assert isinstance(decoded, StopLimitOrder)
        assert decoded == order
