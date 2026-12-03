# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import MagicMock

import avin.data.bybit.bar as bar_mod
import pytest
from avin.data.bybit.bar import BybitBar
from avin.domain.chart.bar import Bar
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame


def _instrument() -> InstrumentInfo:
    return InstrumentInfo(
        provider=Provider.BYBIT,
        iid=InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        name="BTCUSDT",
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={"symbol": "BTCUSDT"},
    )


def _raw_bar(ts_ms: int, close: str) -> list[str]:
    return [str(ts_ms), "100.0", "110.0", "90.0", close, "15.5", "1550.0"]


def test_fetch_bars_reverses_order_and_returns_bar_pack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t0 = Time.from_str("2026-01-10 00:00")
    t1 = Time.from_str("2026-01-10 01:00")
    t2 = Time.from_str("2026-01-10 02:00")
    ms0 = t0.ts // 1_000_000
    ms1 = t1.ts // 1_000_000

    session_mock = MagicMock()
    session_mock.get_kline.return_value = {
        "retCode": 0,
        "result": {
            "list": [
                _raw_bar(ms1, "105.0"),
                _raw_bar(ms0, "102.0"),
            ]
        },
    }
    monkeypatch.setattr(bar_mod, "HTTP", lambda testnet=False: session_mock)

    inst = _instrument()
    tr = TimeRange(t0, t2)
    pack = BybitBar().fetch_bars(inst, TimeFrame.H1, tr)

    assert pack.instrument == inst
    assert pack.tf is TimeFrame.H1
    assert pack.time_range == tr
    assert list(pack) == [
        Bar(t=t0, o=100.0, h=110.0, l=90.0, c=102.0, v=15.5),
        Bar(t=t1, o=100.0, h=110.0, l=90.0, c=105.0, v=15.5),
    ]
    session_mock.get_kline.assert_called_once_with(
        category="linear",
        symbol="BTCUSDT",
        interval="60",
        start=ms0,
        end=(t2.ts // 1_000_000) - 1,
        limit=1000,
    )


def test_fetch_bars_paginates_backwards_until_start_ms(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    t0 = Time.from_str("2026-01-10 00:00")
    t1 = Time.from_str("2026-01-10 01:00")
    t2 = Time.from_str("2026-01-10 02:00")
    t3 = Time.from_str("2026-01-10 03:00")
    ms0 = t0.ts // 1_000_000
    ms1 = t1.ts // 1_000_000
    ms2 = t2.ts // 1_000_000

    session_mock = MagicMock()
    session_mock.get_kline.side_effect = [
        {
            "retCode": 0,
            "result": {"list": [_raw_bar(ms2, "103.0")]},
        },
        {
            "retCode": 0,
            "result": {
                "list": [
                    _raw_bar(ms1, "102.0"),
                    _raw_bar(ms0, "101.0"),
                ]
            },
        },
    ]
    monkeypatch.setattr(bar_mod, "HTTP", lambda testnet=False: session_mock)

    pack = BybitBar().fetch_bars(
        _instrument(), TimeFrame.H1, TimeRange(t0, t3)
    )

    assert [bar.t for bar in pack] == [t0, t1, t2]
    assert [bar.c for bar in pack] == [101.0, 102.0, 103.0]
    assert session_mock.get_kline.call_count == 2
    second_call = session_mock.get_kline.call_args_list[1].kwargs
    assert second_call["end"] == ms2 - 1


def test_fetch_bars_empty_response_returns_empty_pack(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_mock = MagicMock()
    session_mock.get_kline.return_value = {
        "retCode": 0,
        "result": {"list": []},
    }
    monkeypatch.setattr(bar_mod, "HTTP", lambda testnet=False: session_mock)

    tr = TimeRange(
        Time.from_str("2026-01-10 00:00"),
        Time.from_str("2026-01-10 01:00"),
    )
    pack = BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)

    assert len(pack) == 0


def test_fetch_bars_raises_on_invalid_response_and_api_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session_mock = MagicMock()
    monkeypatch.setattr(bar_mod, "HTTP", lambda testnet=False: session_mock)

    tr = TimeRange(
        Time.from_str("2026-01-10 00:00"),
        Time.from_str("2026-01-10 01:00"),
    )

    session_mock.get_kline.return_value = "not_a_dict"
    with pytest.raises(RuntimeError, match="Unexpected Bybit response type"):
        BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)

    session_mock.get_kline.return_value = {
        "retCode": 10001,
        "retMsg": "Invalid parameter",
    }
    with pytest.raises(
        RuntimeError, match=r"Bybit API error \(10001\): Invalid parameter"
    ):
        BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)
