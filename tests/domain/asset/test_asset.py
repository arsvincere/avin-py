# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.asset.tradable_asset import TradableAsset
from avin.domain.chart.chart import Chart
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.ticker import Ticker
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from tests._dataset import btcusdt


class _FakeLoader:
    def __init__(self, chart_h1: Chart, chart_m5: Chart) -> None:
        self._chart_h1 = chart_h1
        self._chart_m5 = chart_m5
        self.last_calls: list[tuple[TimeFrame, int | None]] = []
        self.range_calls: list[tuple[TimeFrame, TimeRange]] = []

    def load_chart(
        self, tf: TimeFrame, bars_count: int | None = None
    ) -> Chart:
        self.last_calls.append((tf, bars_count))
        return self._chart_h1 if tf is TimeFrame.H1 else self._chart_m5

    def load_chart_range(self, tf: TimeFrame, time_range: TimeRange) -> Chart:
        self.range_calls.append((tf, time_range))
        return self._chart_h1 if tf is TimeFrame.H1 else self._chart_m5


def test_abstract_assets_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        BaseAsset(btcusdt.PERPETUAL_INFO)  # type: ignore[abstract]

    with pytest.raises(TypeError):
        TradableAsset(btcusdt.PERPETUAL_INFO)  # type: ignore[abstract]


def test_spot_and_perpetual_creation_and_category_validation() -> None:
    spot = Spot(btcusdt.SPOT_INFO)
    perp = Perpetual(btcusdt.PERPETUAL_INFO)

    assert isinstance(spot, TradableAsset)
    assert isinstance(spot, BaseAsset)
    assert isinstance(perp, TradableAsset)
    assert isinstance(perp, BaseAsset)
    assert str(spot) == "BYBIT.SPOT.BTCUSDT"
    assert str(perp) == "BYBIT.PERPETUAL.BTCUSDT"

    with pytest.raises(ValueError, match="Expected category"):
        Spot(btcusdt.PERPETUAL_INFO)

    with pytest.raises(ValueError, match="Expected category"):
        Perpetual(btcusdt.SPOT_INFO)


def test_asset_proxies_instrument_info_and_rounding() -> None:
    perp = Perpetual(btcusdt.PERPETUAL_INFO)

    assert perp.info() is btcusdt.PERPETUAL_INFO
    assert perp.provider is Provider.BYBIT
    assert perp.iid == btcusdt.PERPETUAL_IID
    assert perp.exchange is Exchange.BYBIT
    assert perp.category is Category.PERPETUAL
    assert perp.ticker == Ticker("BTCUSDT")
    assert perp.name == "BTCUSDT Perpetual"
    assert perp.currency == "USDT"
    assert perp.price_step == Price(0.1)
    assert perp.quantity_step == Quantity(0.001)
    assert perp.round_price(Price(105000.16)) == Price(105000.2)
    assert perp.round_quantity(Quantity(0.1239)) == Quantity(0.123)


def test_asset_set_chart_and_cache_lookup() -> None:
    perp = Perpetual(btcusdt.PERPETUAL_INFO)
    chart_h1 = btcusdt.chart(TimeFrame.H1, btcusdt.PERPETUAL_IID)

    assert not perp.has_chart(TimeFrame.H1)
    assert perp.charts == {}

    perp.set_chart(chart_h1)

    assert perp.has_chart(TimeFrame.H1)
    assert perp.chart(TimeFrame.H1) is chart_h1
    assert perp.charts == {TimeFrame.H1: chart_h1}

    wrong_chart = btcusdt.chart(TimeFrame.H1, btcusdt.SPOT_IID)
    with pytest.raises(ValueError, match="does not match"):
        perp.set_chart(wrong_chart)


def test_asset_loads_charts_via_loader_and_caches_them() -> None:
    chart_h1 = btcusdt.chart(TimeFrame.H1, btcusdt.PERPETUAL_IID)
    chart_m5 = btcusdt.chart(TimeFrame.M5, btcusdt.PERPETUAL_IID)
    loader = _FakeLoader(chart_h1, chart_m5)
    perp = Perpetual(btcusdt.PERPETUAL_INFO, loader=loader)

    # Ленивая загрузка при первом обращении к chart()
    loaded = perp.chart(TimeFrame.H1)
    assert loaded is chart_h1
    assert loader.last_calls == [(TimeFrame.H1, None)]

    # Повторное обращение берёт из кэша, не дёргая loader
    assert perp.chart(TimeFrame.H1) is chart_h1
    assert len(loader.last_calls) == 1

    # Явный вызов load_chart и load_chart_range
    explicit = perp.load_chart(TimeFrame.H1, bars_count=50)
    assert explicit is chart_h1
    assert loader.last_calls[-1] == (TimeFrame.H1, 50)

    tr = TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    )
    loaded_range = perp.load_chart_range(TimeFrame.M5, tr)
    assert loaded_range is chart_m5
    assert loader.range_calls == [(TimeFrame.M5, tr)]


def test_asset_validation_and_missing_loader_errors() -> None:
    perp = Perpetual(btcusdt.PERPETUAL_INFO)

    with pytest.raises(RuntimeError, match="Loader is not attached"):
        perp.chart(TimeFrame.H1)

    with pytest.raises(RuntimeError, match="Loader is not attached"):
        perp.load_chart(TimeFrame.H1)

    tr = TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    )
    with pytest.raises(RuntimeError, match="Loader is not attached"):
        perp.load_chart_range(TimeFrame.H1, tr)

    with pytest.raises(ValueError, match="must be >= 1"):
        perp.load_chart(TimeFrame.H1, bars_count=0)

    with pytest.raises(TypeError, match="Expected int"):
        perp.load_chart(TimeFrame.H1, bars_count=True)


def test_asset_type_errors() -> None:
    with pytest.raises(TypeError, match="Expected InstrumentInfo"):
        Perpetual("not-info")  # type: ignore[arg-type]

    perp = Perpetual(btcusdt.PERPETUAL_INFO)
    tr = TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    )

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        perp.has_chart("1h")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        perp.chart("1h")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Chart"):
        perp.set_chart("not-chart")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        perp.load_chart("1h")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        perp.load_chart_range("1h", tr)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeRange"):
        perp.load_chart_range(TimeFrame.H1, "bad")  # type: ignore[arg-type]
