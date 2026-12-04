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
from avin.domain.market.amount import Amount
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder, Order
from avin.domain.order.order_kind import OrderKind
from avin.domain.time.time import Time


def _iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT"))


class TestMarketOrder:
    def test_kind_and_str(self) -> None:
        order = Order.market(
            _iid(), Side.BUY, Quantity(0.5), reduce_only=True
        )
        assert isinstance(order, MarketOrder)
        assert order.kind is OrderKind.MARKET
        assert order.reduce_only is True
        assert str(order) == "Market [new] Buy BTCUSDT 0.5"

        fill = Fill.new(
            time=Time.from_str("2026-01-15 12:00:00"),
            side=Side.BUY,
            price=Price(90000.0),
            qty=Quantity(0.5),
            commission=Amount(4.5),
            order_id=order.id,
            broker_id="exec-1",
        )
        order.apply_fill(fill)
        assert (
            str(order)
            == "Market [filled] Buy BTCUSDT 90000.0 * 0.5 = 45000.0"
        )

    def test_msgspec_union_roundtrip(self) -> None:
        order = Order.market(_iid(), Side.SELL, Quantity(1.2))
        encoded = msgspec.json.encode(order)
        decoded = msgspec.json.decode(encoded, type=AnyOrder)

        assert isinstance(decoded, MarketOrder)
        assert decoded == order
