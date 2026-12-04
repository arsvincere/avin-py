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
from avin.domain.order.stop import StopOrder


def _iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT"))


class TestStopOrder:
    def test_kind_and_str(self) -> None:
        order = Order.stop(
            _iid(),
            Side.SELL,
            Quantity(0.5),
            Price(92000.0),
            reduce_only=True,
        )
        assert isinstance(order, StopOrder)
        assert order.kind is OrderKind.STOP
        assert order.reduce_only is True
        assert str(order) == "Stop [new] Sell BTCUSDT 92000.0 * 0.5 ~ 46000.0"

    def test_msgspec_union_roundtrip(self) -> None:
        order = Order.stop(_iid(), Side.BUY, Quantity(1.5), Price(98000.0))
        encoded = msgspec.json.encode(order)
        decoded = msgspec.json.decode(encoded, type=AnyOrder)

        assert isinstance(decoded, StopOrder)
        assert decoded == order
