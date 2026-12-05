# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.id import Id
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.market import MarketOrder
from avin.domain.order.order_status import OrderStatus


@pytest.fixture
def btc_iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT"))


@pytest.fixture
def eth_iid() -> InstrumentId:
    return InstrumentId(Exchange.BYBIT, Category.PERPETUAL, Ticker("ETHUSDT"))


def make_order(iid: InstrumentId) -> MarketOrder:
    return MarketOrder(
        id=Id.new(),
        iid=iid,
        side=Side.BUY,
        qty=Quantity(1.0),
        reduce_only=False,
        fills=[],
        ext_id=None,
        status=OrderStatus.NEW,
    )


def test_account_new() -> None:
    acc = Account.new(name="Main", ext_id="acc_1")
    assert acc.name == "Main"
    assert acc.ext_id == "acc_1"
    assert acc.balances == {}
    assert acc.positions == {}
    assert acc.orders == {}
    assert acc.id is not None


def test_account_invariants_empty_strings() -> None:
    with pytest.raises(ValueError, match="name cannot be empty"):
        Account.new(name="   ", ext_id="acc_1")

    with pytest.raises(ValueError, match="external id cannot be empty"):
        Account.new(name="Main", ext_id="")


def test_account_invariants_mismatched_keys(
    btc_iid: InstrumentId, eth_iid: InstrumentId
) -> None:
    usdt_money = Money(Amount(100.0), Currency.USDT)
    with pytest.raises(ValueError, match="Balance key"):
        Account(
            name="Main",
            balances={Currency.RUB: usdt_money},
            positions={},
            orders={},
            id=Id.new(),
            ext_id="acc_1",
        )

    btc_pos = Position(
        iid=btc_iid,
        dir=Direction.LONG,
        qty=Quantity(1.0),
        avg_price=Price(50000.0),
    )
    with pytest.raises(ValueError, match="Position key"):
        Account(
            name="Main",
            balances={},
            positions={eth_iid: btc_pos},
            orders={},
            id=Id.new(),
            ext_id="acc_1",
        )

    order = make_order(btc_iid)
    with pytest.raises(ValueError, match="Order key"):
        Account(
            name="Main",
            balances={},
            positions={},
            orders={Id.new(): order},
            id=Id.new(),
            ext_id="acc_1",
        )


def test_account_balances() -> None:
    acc = Account.new(name="Main", ext_id="acc_1")
    assert acc.balance(Currency.USDT) == Money(Amount(0.0), Currency.USDT)

    usdt = Money(Amount(1500.0), Currency.USDT)
    acc.set_balance(usdt)
    assert acc.balance(Currency.USDT) == usdt
    assert acc.balance(Currency.RUB) == Money(Amount(0.0), Currency.RUB)


def test_account_positions(btc_iid: InstrumentId) -> None:
    acc = Account.new(name="Main", ext_id="acc_1")
    assert acc.position(btc_iid) is None

    pos = Position(
        iid=btc_iid,
        dir=Direction.LONG,
        qty=Quantity(2.0),
        avg_price=Price(60000.0),
    )
    acc.set_position(pos)
    assert acc.position(btc_iid) == pos

    acc.remove_position(btc_iid)
    assert acc.position(btc_iid) is None
    acc.remove_position(btc_iid)


def test_account_orders(btc_iid: InstrumentId) -> None:
    acc = Account.new(name="Main", ext_id="acc_1")
    order = make_order(btc_iid)
    assert acc.order(order.id) is None

    acc.set_order(order)
    assert acc.order(order.id) == order

    acc.remove_order(order.id)
    assert acc.order(order.id) is None
    acc.remove_order(order.id)
