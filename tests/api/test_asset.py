# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.api.asset import Asset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year
from avin.runtime.context import Context
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from tests._dataset import btcusdt


@pytest.fixture
def populated_ctx(tmp_ctx: Context) -> Context:
    inst_storage = InstrumentsStorage(tmp_ctx.ws.dirs.instruments)
    inst_storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL),
        [btcusdt.PERPETUAL_INFO],
    )
    inst_storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT),
        [btcusdt.SPOT_INFO],
    )

    sber_info = InstrumentInfo(
        provider=Provider.BYBIT,
        iid=InstrumentId.parse("MOEX.SHARE.SBER"),
        name="Sberbank",
        currency="RUB",
        price_step=Price(0.01),
        quantity_step=Quantity(1),
        raw_info={"symbol": "SBER"},
    )
    inst_storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.MOEX, Category.SHARE),
        [sber_info],
    )

    data_storage = DataStorage(tmp_ctx.ws.dirs.market_data)
    data_storage.save_file(
        DataKey(
            Provider.BYBIT,
            btcusdt.PERPETUAL_IID,
            MarketData.BAR_1H,
            Year(2025),
        ),
        btcusdt.df(TimeFrame.H1),
    )
    data_storage.save_file(
        DataKey(
            Provider.BYBIT,
            btcusdt.PERPETUAL_IID,
            MarketData.BAR_5M,
            Year(2025),
        ),
        btcusdt.df(TimeFrame.M5),
    )
    return tmp_ctx


def test_asset_constructors_and_provider_resolution(
    populated_ctx: Context,
) -> None:
    perp_from_call = Asset("BYBIT.PERPETUAL.BTCUSDT")
    assert isinstance(perp_from_call, Perpetual)
    assert perp_from_call.info() == btcusdt.PERPETUAL_INFO

    perp_explicit = Asset.perpetual(btcusdt.PERPETUAL_IID)
    assert isinstance(perp_explicit, Perpetual)

    spot = Asset.spot("BYBIT.SPOT.BTCUSDT", provider=Provider.BYBIT)
    assert isinstance(spot, Spot)
    assert spot.info() == btcusdt.SPOT_INFO


def test_asset_end_to_end_chart_loading(populated_ctx: Context) -> None:
    btc = Asset("BYBIT.PERPETUAL.BTCUSDT")

    # Ленивая загрузка 1H графика (в датасете 168 баров, bars_count=500)
    chart_h1 = btc.chart(TimeFrame.H1)
    assert len(chart_h1) == 168
    assert btc.has_chart(TimeFrame.H1)

    # Загрузка 5M графика за фиксированный TimeRange
    tr = TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 02:00"),
    )
    chart_m5 = btc.load_chart_range(TimeFrame.M5, tr)
    assert len(chart_m5) == 24
    assert btc.chart(TimeFrame.M5) is chart_m5


def test_asset_errors_and_validation(populated_ctx: Context) -> None:
    # MOEX разрешает провайдера из cfg.data_provider (bybit),
    # но категория SHARE пока не поддерживается
    with pytest.raises(ValueError, match="Unsupported asset category"):
        Asset("MOEX.SHARE.SBER")

    with pytest.raises(ValueError, match="Expected category"):
        Asset.spot("BYBIT.PERPETUAL.BTCUSDT")

    with pytest.raises(ValueError, match="Expected category"):
        Asset.perpetual("BYBIT.SPOT.BTCUSDT")

    with pytest.raises(LookupError):
        Asset("BYBIT.SPOT.ETHUSDT")

    with pytest.raises(TypeError, match="Expected str or InstrumentId"):
        Asset(123)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Provider"):
        Asset("BYBIT.SPOT.BTCUSDT", provider="bybit")  # type: ignore[arg-type]


def test_asset_new_spot_and_unresolved_provider(
    populated_ctx: Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    spot = Asset("BYBIT.SPOT.BTCUSDT")
    assert isinstance(spot, Spot)
    assert spot.info() == btcusdt.SPOT_INFO

    monkeypatch.setattr(
        type(populated_ctx.ws.cfg),
        "data_provider",
        property(lambda self: None),
    )
    with pytest.raises(ValueError, match="Cannot resolve data provider"):
        Asset("MOEX.SHARE.SBER")
