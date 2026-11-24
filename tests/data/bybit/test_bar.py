# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from avin.data.bybit import bar as bar_mod
from avin.data.bybit.bar import BybitBar
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame


def _instrument(iid: str = "BYBIT.PERPETUAL.BTCUSDT") -> InstrumentInfo:
    return InstrumentInfo(
        provider=DataProvider.BYBIT,
        iid=InstrumentId.parse(iid),
        name="BTCUSDT",
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={},
    )


def _raw_kline(time_str: str, close: str = "105.0") -> list[str]:
    ms = Time.from_str(time_str).ts // 1_000_000
    return [str(ms), "100.0", "110.0", "95.0", close, "10.0", "1000.0"]


@pytest.fixture()
def mock_session(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    session = MagicMock()
    monkeypatch.setattr(bar_mod, "HTTP", lambda **_: session)
    return session


def test_fetch_bars_single_batch(mock_session: MagicMock) -> None:
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 00:03"),
    )
    # Bybit returns newest first
    mock_session.get_kline.return_value = {
        "retCode": 0,
        "result": {
            "list": [
                _raw_kline("2026-01-10 00:02", close="102.0"),
                _raw_kline("2026-01-10 00:01", close="101.0"),
                _raw_kline("2026-01-10 00:00", close="100.0"),
            ]
        },
    }

    inst = _instrument()
    pack = BybitBar().fetch_bars(inst, TimeFrame.M1, tr)

    assert pack.instrument == inst
    assert pack.tf is TimeFrame.M1
    assert pack.range == tr
    assert len(pack) == 3
    assert [b.c for b in pack] == [100.0, 101.0, 102.0]

    start_ms = tr.begin.ts // 1_000_000
    end_ms = tr.end.ts // 1_000_000 - 1
    mock_session.get_kline.assert_called_once_with(
        category="linear",
        symbol="BTCUSDT",
        interval="1",
        start=start_ms,
        end=end_ms,
        limit=1000,
    )


def test_fetch_bars_pagination(mock_session: MagicMock) -> None:
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 00:04"),
    )
    mock_session.get_kline.side_effect = [
        {
            "retCode": 0,
            "result": {
                "list": [
                    _raw_kline("2026-01-10 00:03", close="103.0"),
                    _raw_kline("2026-01-10 00:02", close="102.0"),
                ]
            },
        },
        {
            "retCode": 0,
            "result": {
                "list": [
                    _raw_kline("2026-01-10 00:01", close="101.0"),
                    _raw_kline("2026-01-10 00:00", close="100.0"),
                ]
            },
        },
    ]

    pack = BybitBar().fetch_bars(
        _instrument("BYBIT.CRYPTO.BTCUSDT"), TimeFrame.M1, tr
    )

    assert len(pack) == 4
    assert [b.c for b in pack] == [100.0, 101.0, 102.0, 103.0]
    assert mock_session.get_kline.call_count == 2

    _, second_call = mock_session.get_kline.call_args_list
    expected_end = Time.from_str("2026-01-10 00:02").ts // 1_000_000 - 1
    assert second_call.kwargs["category"] == "spot"
    assert second_call.kwargs["end"] == expected_end


def test_fetch_bars_empty(mock_session: MagicMock) -> None:
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )
    mock_session.get_kline.return_value = {
        "retCode": 0,
        "result": {"list": []},
    }

    pack = BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)

    assert pack.is_empty


def test_fetch_bars_unexpected_response_type(
    mock_session: MagicMock,
) -> None:
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )
    mock_session.get_kline.return_value = "invalid"

    with pytest.raises(RuntimeError, match="Unexpected Bybit response type"):
        BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)


def test_fetch_bars_api_error(mock_session: MagicMock) -> None:
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )
    mock_session.get_kline.return_value = {
        "retCode": 10001,
        "retMsg": "Invalid symbol",
    }

    with pytest.raises(RuntimeError, match="Bybit API error"):
        BybitBar().fetch_bars(_instrument(), TimeFrame.H1, tr)
