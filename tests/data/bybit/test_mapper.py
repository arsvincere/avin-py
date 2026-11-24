# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import avin.data.bybit.mapper as mapper
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time
from avin.domain.timeframe import TimeFrame


@pytest.mark.parametrize(
    ("category", "expected"),
    [
        (Category.CRYPTO, "spot"),
        (Category.PERPETUAL, "linear"),
    ],
)
def test_to_bybit_category(category: Category, expected: str) -> None:
    assert mapper.to_bybit_category(category) == expected


def test_to_bybit_category_unsupported() -> None:
    with pytest.raises(ValueError, match="Unsupported Bybit category"):
        mapper.to_bybit_category(Category.SHARE)


@pytest.mark.parametrize(
    ("tf", "expected"),
    [
        (TimeFrame.M1, "1"),
        (TimeFrame.M5, "5"),
        (TimeFrame.M15, "15"),
        (TimeFrame.H1, "60"),
        (TimeFrame.H4, "240"),
        (TimeFrame.DAY, "D"),
        (TimeFrame.WEEK, "W"),
        (TimeFrame.MONTH, "M"),
    ],
)
def test_to_bybit_interval(tf: TimeFrame, expected: str) -> None:
    assert mapper.to_bybit_interval(tf) == expected


def test_to_bybit_interval_unsupported() -> None:
    with pytest.raises(ValueError, match="Unsupported Bybit timeframe"):
        mapper.to_bybit_interval(TimeFrame.M10)


def test_time_ms_conversion() -> None:
    t = Time.from_str("2026-01-15 12:30:00")
    ms = mapper.to_bybit_ms(t)

    assert mapper.from_bybit_ms(ms) == t
    assert mapper.from_bybit_ms(str(ms)) == t


def test_to_bar() -> None:
    t = Time.from_str("2026-01-15 12:00:00")
    raw = [
        str(mapper.to_bybit_ms(t)),
        "100.0",
        "110.5",
        "95.0",
        "105.2",
        "42.5",
        "4300.0",
    ]

    bar = mapper.to_bar(raw)

    assert bar == Bar(t=t, o=100.0, h=110.5, l=95.0, c=105.2, v=42.5)


def test_crypto_to_instrument() -> None:
    raw = [
        {
            "symbol": "ETHUSDT",
            "quoteCoin": "USDT",
            "priceFilter": {"tickSize": "0.01"},
            "lotSizeFilter": {"basePrecision": "0.0001"},
        }
    ]

    result = mapper.crypto_to_instrument(raw)

    assert len(result) == 1
    info = result[0]
    assert info.provider is DataProvider.BYBIT
    assert info.iid == InstrumentId.parse("BYBIT.CRYPTO.ETHUSDT")
    assert info.name == "ETHUSDT"
    assert info.currency == "USDT"
    assert info.price_step == Price(0.01)
    assert info.quantity_step == Quantity(0.0001)


def test_perpetual_to_instrument() -> None:
    raw = [
        {
            "symbol": "BTCUSDT",
            "quoteCoin": "USDT",
            "priceFilter": {"tickSize": "0.10"},
            "lotSizeFilter": {"qtyStep": "0.001"},
        }
    ]

    result = mapper.perpetual_to_instrument(raw)

    assert len(result) == 1
    info = result[0]
    assert info.provider is DataProvider.BYBIT
    assert info.iid == InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    assert info.exchange is Exchange.BYBIT
    assert info.price_step == Price(0.1)
    assert info.quantity_step == Quantity(0.001)
