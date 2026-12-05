# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.account.position import Position
from avin.domain.id import Id
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.direction import Direction
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.time.time import Time


@pytest.fixture
def iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT"))


def make_fill(side: Side, price: float, qty: float) -> Fill:
    return Fill.new(
        time=Time(1_700_000_000_000_000_000),
        side=side,
        price=Price(price),
        qty=Quantity(qty),
        commission=Amount(0.5),
        order_id=Id.new(),
        broker_id="b_1",
    )


def test_position_init_and_invariants(iid: InstrumentId) -> None:
    pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(2.0),
        avg_price=Price(50000.0),
    )
    assert pos.val == Amount(100000.0)

    with pytest.raises(ValueError, match="must be positive"):
        Position(
            iid=iid,
            dir=Direction.LONG,
            qty=Quantity(0.0),
            avg_price=Price(50000.0),
        )


def test_position_from_fill(iid: InstrumentId) -> None:
    buy_fill = make_fill(Side.BUY, 50000.0, 1.5)
    long_pos = Position.from_fill(iid, buy_fill)
    assert long_pos.iid == iid
    assert long_pos.dir is Direction.LONG
    assert long_pos.qty == Quantity(1.5)
    assert long_pos.avg_price == Price(50000.0)

    sell_fill = make_fill(Side.SELL, 60000.0, 2.0)
    short_pos = Position.from_fill(iid, sell_fill)
    assert short_pos.dir is Direction.SHORT
    assert short_pos.qty == Quantity(2.0)
    assert short_pos.avg_price == Price(60000.0)


def test_position_pnl(iid: InstrumentId) -> None:
    long_pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(2.0),
        avg_price=Price(50000.0),
    )
    assert long_pos.unrealized_pnl(Price(55000.0)) == Amount(10000.0)
    assert long_pos.pnl_percent(Price(55000.0)) == 10.0

    short_pos = Position(
        iid=iid,
        dir=Direction.SHORT,
        qty=Quantity(2.0),
        avg_price=Price(50000.0),
    )
    assert short_pos.unrealized_pnl(Price(45000.0)) == Amount(10000.0)
    assert short_pos.pnl_percent(Price(45000.0)) == 10.0

    zero_price_pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(1.0),
        avg_price=Price(0.0),
    )
    assert zero_price_pos.pnl_percent(Price(100.0)) == 0.0


def test_position_apply_fill_increase(iid: InstrumentId) -> None:
    pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(1.0),
        avg_price=Price(50000.0),
    )
    fill = make_fill(Side.BUY, 60000.0, 1.0)
    updated = pos.apply_fill(fill)
    assert updated is not None
    assert updated.dir is Direction.LONG
    assert updated.qty == Quantity(2.0)
    assert updated.avg_price == Price(55000.0)


def test_position_apply_fill_partial_close(iid: InstrumentId) -> None:
    pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(3.0),
        avg_price=Price(50000.0),
    )
    fill = make_fill(Side.SELL, 60000.0, 1.0)
    updated = pos.apply_fill(fill)
    assert updated is not None
    assert updated.dir is Direction.LONG
    assert updated.qty == Quantity(2.0)
    assert updated.avg_price == Price(50000.0)


def test_position_apply_fill_full_close(iid: InstrumentId) -> None:
    pos = Position(
        iid=iid,
        dir=Direction.SHORT,
        qty=Quantity(2.0),
        avg_price=Price(50000.0),
    )
    fill = make_fill(Side.BUY, 48000.0, 2.0)
    assert pos.apply_fill(fill) is None


def test_position_apply_fill_flip(iid: InstrumentId) -> None:
    pos = Position(
        iid=iid,
        dir=Direction.LONG,
        qty=Quantity(1.0),
        avg_price=Price(50000.0),
    )
    fill = make_fill(Side.SELL, 52000.0, 2.5)
    flipped = pos.apply_fill(fill)
    assert flipped is not None
    assert flipped.dir is Direction.SHORT
    assert flipped.qty == Quantity(1.5)
    assert flipped.avg_price == Price(52000.0)
