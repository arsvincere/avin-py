# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
from avin.data.bybit import instrument as bybit_mod
from avin.data.bybit.instrument import BybitInstrument
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.price import Price
from avin.domain.quantity import Quantity


def _spot_item(
    symbol: str = "BTCUSDT",
    status: str = "Trading",
    tick_size: str = "0.01",
    base_precision: str = "0.000001",
) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "baseCoin": "BTC",
        "quoteCoin": "USDT",
        "status": status,
        "priceFilter": {"tickSize": tick_size},
        "lotSizeFilter": {"basePrecision": base_precision},
    }


def _perp_item(
    symbol: str = "BTCUSDT",
    contract_type: str = "LinearPerpetual",
    status: str = "Trading",
    tick_size: str = "0.10",
    qty_step: str = "0.001",
) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "contractType": contract_type,
        "baseCoin": "BTC",
        "quoteCoin": "USDT",
        "status": status,
        "priceFilter": {"tickSize": tick_size},
        "lotSizeFilter": {"qtyStep": qty_step},
    }


@pytest.fixture()
def mock_session(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    session = MagicMock()
    monkeypatch.setattr(bybit_mod, "HTTP", lambda **_: session)
    return session


def test_fetch_crypto_success(mock_session: MagicMock) -> None:
    active = _spot_item("ETHUSDT", tick_size="0.05", base_precision="0.0001")
    closed = _spot_item("OLDUSDT", status="Closed")
    mock_session.get_instruments_info.return_value = {
        "retCode": 0,
        "result": {"list": [active, closed]},
    }

    pack = BybitInstrument().fetch_crypto()

    assert pack.provider is DataProvider.BYBIT
    assert pack.exchange is Exchange.BYBIT
    assert pack.category is Category.CRYPTO
    assert len(pack) == 1

    i = pack.instruments[0]
    assert i.iid == InstrumentId.parse("BYBIT.CRYPTO.ETHUSDT")
    assert i.name == "ETHUSDT"
    assert i.currency == "USDT"
    assert i.price_step == Price(0.05)
    assert i.quantity_step == Quantity(0.0001)
    assert i.raw_info == active
    mock_session.get_instruments_info.assert_called_once_with(category="spot")


def test_fetch_crypto_empty_raises_value_error(
    mock_session: MagicMock,
) -> None:
    mock_session.get_instruments_info.return_value = {
        "retCode": 0,
        "result": {"list": [_spot_item(status="Closed")]},
    }

    with pytest.raises(ValueError, match="cannot be empty"):
        BybitInstrument().fetch_crypto()


def test_fetch_perpetual_pagination_and_filtering(
    mock_session: MagicMock,
) -> None:
    btc = _perp_item("BTCUSDT", tick_size="0.10", qty_step="0.001")
    future = _perp_item("BTC-28MAR26", contract_type="LinearFutures")
    eth = _perp_item("ETHUSDT", tick_size="0.01", qty_step="0.01")
    closed = _perp_item("SOLUSDT", status="Closed")

    mock_session.get_instruments_info.side_effect = [
        {
            "retCode": 0,
            "result": {
                "list": [btc, future],
                "nextPageCursor": "cursor_2",
            },
        },
        {
            "retCode": 0,
            "result": {
                "list": [eth, closed],
                "nextPageCursor": "",
            },
        },
    ]

    pack = BybitInstrument().fetch_perpetual()

    assert pack.provider is DataProvider.BYBIT
    assert pack.exchange is Exchange.BYBIT
    assert pack.category is Category.PERPETUAL
    assert len(pack) == 2

    first, second = pack.instruments
    assert first.iid == InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    assert first.price_step == Price(0.1)
    assert first.quantity_step == Quantity(0.001)
    assert first.raw_info == btc

    assert second.iid == InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT")
    assert second.price_step == Price(0.01)
    assert second.quantity_step == Quantity(0.01)

    assert mock_session.get_instruments_info.call_count == 2


def test_fetch_perpetual_empty_raises_value_error(
    mock_session: MagicMock,
) -> None:
    mock_session.get_instruments_info.return_value = {
        "retCode": 0,
        "result": {
            "list": [_perp_item(contract_type="LinearFutures")],
            "nextPageCursor": "",
        },
    }

    with pytest.raises(ValueError, match="cannot be empty"):
        BybitInstrument().fetch_perpetual()


@pytest.mark.parametrize("method_name", ["fetch_crypto", "fetch_perpetual"])
def test_fetch_unexpected_response_type(
    mock_session: MagicMock, method_name: str
) -> None:
    mock_session.get_instruments_info.return_value = ["not", "a", "dict"]
    fetcher = getattr(BybitInstrument(), method_name)

    with pytest.raises(RuntimeError, match="Unexpected Bybit response type"):
        fetcher()


@pytest.mark.parametrize("method_name", ["fetch_crypto", "fetch_perpetual"])
def test_fetch_api_error(mock_session: MagicMock, method_name: str) -> None:
    mock_session.get_instruments_info.return_value = {
        "retCode": 10001,
        "retMsg": "Invalid parameter",
    }
    fetcher = getattr(BybitInstrument(), method_name)

    with pytest.raises(RuntimeError, match="Bybit API error"):
        fetcher()
