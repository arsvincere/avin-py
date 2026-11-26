# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import click
import pytest
from avin.cli.types import CATEGORY, EXCHANGE, INSTRUMENT_ID, PROVIDER
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", DataProvider.BYBIT),
        ("BYBIT", DataProvider.BYBIT),
        ("tbank", DataProvider.TBANK),
        ("moexalgo", DataProvider.MOEXALGO),
        (DataProvider.BYBIT, DataProvider.BYBIT),
    ],
)
def test_provider_choice_valid(raw: object, expected: DataProvider) -> None:
    assert PROVIDER.convert(raw, None, None) is expected


def test_provider_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        PROVIDER.convert("binance", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", Exchange.BYBIT),
        ("MOEX", Exchange.MOEX),
        (Exchange.MOEX, Exchange.MOEX),
    ],
)
def test_exchange_choice_valid(raw: object, expected: Exchange) -> None:
    assert EXCHANGE.convert(raw, None, None) is expected


def test_exchange_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        EXCHANGE.convert("nyse", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("crypto", Category.CRYPTO),
        ("PERPETUAL", Category.PERPETUAL),
        ("share", Category.SHARE),
        (Category.FUTURE, Category.FUTURE),
    ],
)
def test_category_choice_valid(raw: object, expected: Category) -> None:
    assert CATEGORY.convert(raw, None, None) is expected


def test_category_choice_invalid() -> None:
    with pytest.raises(click.BadParameter):
        CATEGORY.convert("unknown", None, None)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "bybit.perpetual.btcusdt",
            InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        ),
        (
            "MOEX.SHARE.SBER",
            InstrumentId.parse("MOEX.SHARE.SBER"),
        ),
        (
            InstrumentId.parse("BYBIT.CRYPTO.ETHUSDT"),
            InstrumentId.parse("BYBIT.CRYPTO.ETHUSDT"),
        ),
    ],
)
def test_instrument_id_type_valid(
    raw: object, expected: InstrumentId
) -> None:
    assert INSTRUMENT_ID.convert(raw, None, None) == expected


@pytest.mark.parametrize("bad_value", ["invalid", "bybit.btcusdt", ""])
def test_instrument_id_type_invalid(bad_value: str) -> None:
    with pytest.raises(click.BadParameter):
        INSTRUMENT_ID.convert(bad_value, None, None)
