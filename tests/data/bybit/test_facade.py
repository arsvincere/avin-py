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
from avin.data.bybit import facade as facade_mod
from avin.data.bybit.facade import BybitProvider
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame


def _instrument(
    provider: DataProvider = DataProvider.BYBIT,
    iid: str = "BYBIT.PERPETUAL.BTCUSDT",
    raw_info: dict[str, Any] | None = None,
) -> InstrumentInfo:
    return InstrumentInfo(
        provider=provider,
        iid=InstrumentId.parse(iid),
        name="BTCUSDT",
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={} if raw_info is None else raw_info,
    )


def _pack(category: Category) -> InstrumentPack:
    iid = f"BYBIT.{category.key().upper()}.BTCUSDT"
    return InstrumentPack(
        provider=DataProvider.BYBIT,
        exchange=Exchange.BYBIT,
        category=category,
        instruments=[_instrument(iid=iid)],
    )


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    sleep_mock = MagicMock()
    monkeypatch.setattr(facade_mod.time, "sleep", sleep_mock)
    return sleep_mock


def test_available_market_data() -> None:
    data = BybitProvider.available_market_data()

    assert data == [
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        MarketData.BAR_15M,
        MarketData.BAR_1H,
        MarketData.BAR_4H,
        MarketData.BAR_DAY,
        MarketData.BAR_WEEK,
        MarketData.BAR_MONTH,
    ]


def test_first_available_time_perpetual_with_launch_time() -> None:
    inst = _instrument(
        iid="BYBIT.PERPETUAL.BTCUSDT",
        raw_info={"launchTime": "1584230400000"},
    )

    t = BybitProvider.first_available_time(inst, MarketData.BAR_1M)

    assert t == Time.from_str("2020-03-15")


def test_first_available_time_perpetual_fallback() -> None:
    inst = _instrument(iid="BYBIT.PERPETUAL.BTCUSDT", raw_info={})

    t = BybitProvider.first_available_time(inst, MarketData.BAR_DAY)

    assert t == Time.from_str("2018-03-01")


def test_first_available_time_crypto() -> None:
    inst = _instrument(iid="BYBIT.CRYPTO.ETHUSDT", raw_info={})

    t = BybitProvider.first_available_time(inst, MarketData.BAR_1H)

    assert t == Time.from_str("2021-07-01")


@pytest.mark.parametrize(
    ("args", "exc_type", "match"),
    [
        (
            ("BTCUSDT", MarketData.BAR_1M),
            TypeError,
            "Expected InstrumentInfo",
        ),
        (
            (
                _instrument(
                    provider=DataProvider.TBANK, iid="MOEX.SHARE.SBER"
                ),
                MarketData.BAR_1M,
            ),
            ValueError,
            "Expected BYBIT instrument",
        ),
        (
            (_instrument(), "bar_1m"),
            TypeError,
            "Expected MarketData",
        ),
        (
            (_instrument(), MarketData.BAR_10M),
            ValueError,
            "Unsupported Bybit market data",
        ),
    ],
)
def test_first_available_time_invalid_args(
    args: tuple[object, object],
    exc_type: type[Exception],
    match: str,
) -> None:
    with pytest.raises(exc_type, match=match):
        BybitProvider.first_available_time(*args)  # type: ignore[arg-type]


def test_fetch_instruments_success(monkeypatch: pytest.MonkeyPatch) -> None:
    crypto_pack = _pack(Category.CRYPTO)
    perp_pack = _pack(Category.PERPETUAL)

    inst_mock = MagicMock()
    inst_mock.fetch_crypto.return_value = crypto_pack
    inst_mock.fetch_perpetual.return_value = perp_pack
    monkeypatch.setattr(facade_mod, "BybitInstrument", lambda: inst_mock)

    result = BybitProvider.fetch_instruments()

    assert result == [crypto_pack, perp_pack]


def test_fetch_instruments_retry_then_success(
    monkeypatch: pytest.MonkeyPatch, no_sleep: MagicMock
) -> None:
    crypto_pack = _pack(Category.CRYPTO)
    perp_pack = _pack(Category.PERPETUAL)

    inst_mock = MagicMock()
    inst_mock.fetch_crypto.side_effect = [
        RuntimeError("temp error 1"),
        RuntimeError("temp error 2"),
        crypto_pack,
    ]
    inst_mock.fetch_perpetual.return_value = perp_pack
    monkeypatch.setattr(facade_mod, "BybitInstrument", lambda: inst_mock)

    result = BybitProvider.fetch_instruments()

    assert result == [crypto_pack, perp_pack]
    assert inst_mock.fetch_crypto.call_count == 3
    assert no_sleep.call_count == 2


def test_fetch_instruments_fails_after_max_attempts(
    monkeypatch: pytest.MonkeyPatch, no_sleep: MagicMock
) -> None:
    inst_mock = MagicMock()
    inst_mock.fetch_crypto.side_effect = RuntimeError("network down")
    monkeypatch.setattr(facade_mod, "BybitInstrument", lambda: inst_mock)

    with pytest.raises(
        RuntimeError,
        match="Failed to fetch Bybit crypto instruments after 3 attempts.",
    ):
        BybitProvider.fetch_instruments()

    assert inst_mock.fetch_crypto.call_count == 3
    assert no_sleep.call_count == 2
    inst_mock.fetch_perpetual.assert_not_called()


def test_fetch_bars_success(monkeypatch: pytest.MonkeyPatch) -> None:
    inst = _instrument()
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )
    expected = BarPack(inst, TimeFrame.H1, tr, ())

    bar_mock = MagicMock()
    bar_mock.fetch_bars.return_value = expected
    monkeypatch.setattr(facade_mod, "BybitBar", lambda: bar_mock)

    result = BybitProvider.fetch_bars(inst, TimeFrame.H1, tr)

    assert result is expected
    bar_mock.fetch_bars.assert_called_once_with(inst, TimeFrame.H1, tr)


def test_fetch_bars_wrong_provider() -> None:
    inst = _instrument(provider=DataProvider.TBANK)
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )

    with pytest.raises(ValueError, match="Expected BYBIT instrument"):
        BybitProvider.fetch_bars(inst, TimeFrame.H1, tr)


def test_fetch_bars_empty_range(monkeypatch: pytest.MonkeyPatch) -> None:
    inst = _instrument()
    t = Time.from_str("2026-01-10 00:00")
    tr = TimeRange(begin=t, end=t)

    bar_cls = MagicMock()
    monkeypatch.setattr(facade_mod, "BybitBar", bar_cls)

    with pytest.raises(
        ValueError, match="Cannot fetch bars for empty time range"
    ):
        BybitProvider.fetch_bars(inst, TimeFrame.H1, tr)

    bar_cls.assert_not_called()


def test_fetch_bars_fails_after_max_attempts(
    monkeypatch: pytest.MonkeyPatch, no_sleep: MagicMock
) -> None:
    inst = _instrument()
    tr = TimeRange(
        begin=Time.from_str("2026-01-10 00:00"),
        end=Time.from_str("2026-01-10 01:00"),
    )

    bar_mock = MagicMock()
    bar_mock.fetch_bars.side_effect = RuntimeError("timeout")
    monkeypatch.setattr(facade_mod, "BybitBar", lambda: bar_mock)

    with pytest.raises(RuntimeError, match="after 3 attempts."):
        BybitProvider.fetch_bars(inst, TimeFrame.H1, tr)

    assert bar_mock.fetch_bars.call_count == 3
    assert no_sleep.call_count == 2
