# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest
from avin.domain.chart.chart import Chart
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year
from avin.service.data.df import Schema
from avin.service.data.loader import DataLoader
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from tests._dataset import btcusdt


@pytest.fixture
def storage_with_h1(tmp_path: Path) -> DataStorage:
    storage = DataStorage(tmp_path)
    key = DataKey(
        Provider.BYBIT,
        btcusdt.PERPETUAL_IID,
        MarketData.BAR_1H,
        Year(2025),
    )
    storage.save_file(key, btcusdt.df(TimeFrame.H1))
    return storage


def test_load_chart_uses_explicit_and_default_bars_count(
    storage_with_h1: DataStorage,
) -> None:
    loader = DataLoader(
        btcusdt.PERPETUAL_INFO, storage_with_h1, default_bars_count=24
    )

    chart_default = loader.load_chart(TimeFrame.H1)
    assert isinstance(chart_default, Chart)
    assert chart_default.iid == btcusdt.PERPETUAL_IID
    assert chart_default.tf is TimeFrame.H1
    assert len(chart_default) == 24

    chart_explicit = loader.load_chart(TimeFrame.H1, bars_count=10)
    assert len(chart_explicit) == 10
    assert chart_explicit.last == chart_default.last


def test_load_chart_range_returns_filtered_chart(
    storage_with_h1: DataStorage,
) -> None:
    loader = DataLoader(
        btcusdt.PERPETUAL_INFO, storage_with_h1, default_bars_count=50
    )
    tr = TimeRange(
        Time.from_str("2025-06-02 00:00"),
        Time.from_str("2025-06-03 00:00"),
    )

    chart = loader.load_chart_range(TimeFrame.H1, tr)

    assert len(chart) == 24
    assert chart.first is not None
    assert chart.last is not None
    assert chart.first.t == Time.from_str("2025-06-02 00:00")
    assert chart.last.t == Time.from_str("2025-06-02 23:00")


def test_load_chart_raises_when_missing_or_empty_range(
    storage_with_h1: DataStorage,
) -> None:
    loader = DataLoader(
        btcusdt.PERPETUAL_INFO, storage_with_h1, default_bars_count=10
    )

    with pytest.raises(FileNotFoundError):
        loader.load_chart(TimeFrame.M5)

    empty_tr = TimeRange(
        Time.from_str("2025-01-01 00:00"),
        Time.from_str("2025-01-02 00:00"),
    )
    with pytest.raises(LookupError, match="No bars found"):
        loader.load_chart_range(TimeFrame.H1, empty_tr)


def test_loader_init_validation(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)

    with pytest.raises(TypeError, match="Expected InstrumentInfo"):
        DataLoader("bad", storage, 10)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected DataStorage"):
        DataLoader(btcusdt.PERPETUAL_INFO, "bad", 10)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected int"):
        DataLoader(btcusdt.PERPETUAL_INFO, storage, True)

    with pytest.raises(ValueError, match="must be >= 1"):
        DataLoader(btcusdt.PERPETUAL_INFO, storage, 0)


def test_loader_method_type_errors_and_empty_last(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    loader = DataLoader(
        btcusdt.PERPETUAL_INFO, storage, default_bars_count=10
    )
    tr = TimeRange(
        Time.from_str("2025-06-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    )

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        loader.load_chart("1h")  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        loader.load_chart_range("1h", tr)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeRange"):
        loader.load_chart_range(TimeFrame.H1, "bad")  # type: ignore[arg-type]

    key = DataKey(
        Provider.BYBIT,
        btcusdt.PERPETUAL_IID,
        MarketData.BAR_1H,
        Year(2025),
    )
    path = tmp_path / key.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=Schema.BAR).write_parquet(path)

    with pytest.raises(LookupError, match="No bars found"):
        loader.load_chart(TimeFrame.H1)
