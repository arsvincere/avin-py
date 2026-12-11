# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl
import pytest
from avin.domain.asset.perpetual import Perpetual
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.runtime.context import Context
from avin.sdk.asset import Asset
from avin.service.data.df import Schema
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from avin.system.analytics.bar.profiler import BarProfiler
from avin.system.analytics.bar.stat import BarFeat
from avin.system.analytics.size import Size
from avin.system.analytics.sz import Sz
from tests._dataset import btcusdt


@pytest.fixture
def populated_ctx(tmp_ctx: Context) -> Context:
    inst_storage = InstrumentsStorage(tmp_ctx.wsp.dirs.instruments)
    inst_storage.save(
        InstrumentsKey(
            Provider.BYBIT,
            btcusdt.PERPETUAL_IID.exchange,
            btcusdt.PERPETUAL_IID.category,
        ),
        [btcusdt.PERPETUAL_INFO],
    )

    data_storage = DataStorage(tmp_ctx.wsp.dirs.market_data)
    data_storage.save_file(
        DataKey(
            Provider.BYBIT,
            btcusdt.PERPETUAL_IID,
            MarketData.BAR_1H,
            Year(2025),
        ),
        btcusdt.df(TimeFrame.H1),
    )
    return tmp_ctx


def test_bar_profiler_validation_errors(tmp_ctx: Context) -> None:
    profiler = BarProfiler(tmp_ctx.service)
    asset = Perpetual(btcusdt.PERPETUAL_INFO)

    with pytest.raises(ValueError, match="'assets' must not be empty"):
        profiler.run([], [TimeFrame.H1], [BarFeat.RANGE])

    with pytest.raises(ValueError, match="'timeframes' must not be empty"):
        profiler.run([asset], [], [BarFeat.RANGE])

    with pytest.raises(ValueError, match="'feats' must not be empty"):
        profiler.run([asset], [TimeFrame.H1], [])


def test_bar_profiler_run_query_and_zero_volume_branch(
    populated_ctx: Context,
) -> None:
    profiler = BarProfiler(populated_ctx.service)
    profiler.clear_cache()

    asset = Asset.perpetual(btcusdt.PERPETUAL_IID)
    feats = BarFeat.all()
    profiler.run([asset], [TimeFrame.H1], feats)

    summary = profiler.summary(asset, TimeFrame.H1)
    assert summary.iid == btcusdt.PERPETUAL_IID
    assert summary.tf is TimeFrame.H1
    assert summary.count == 168

    dist_range = profiler.dist(asset, TimeFrame.H1, BarFeat.RANGE)
    assert dist_range.cdf_vals[-1] == 1.0

    assert profiler.sz_bins(asset, TimeFrame.H1, BarFeat.RANGE) == (
        summary[BarFeat.RANGE].sz_bins
    )
    assert profiler.size_bins(asset, TimeFrame.H1, BarFeat.RANGE) == (
        summary[BarFeat.RANGE].size_bins
    )

    sample_bar = btcusdt.bars(TimeFrame.H1)[0]
    for feat in feats:
        assert isinstance(
            profiler.sz_of(asset, TimeFrame.H1, sample_bar, feat), Sz
        )
        assert isinstance(
            profiler.size_of(asset, TimeFrame.H1, sample_bar, feat), Size
        )

    zero_open_bar = Bar(Time(0), 0.0, 10.0, 5.0, 8.0, 100.0)
    assert (
        profiler.sz_of(asset, TimeFrame.H1, zero_open_bar, BarFeat.RANGE)
        is Sz.XXS
    )

    # Zero-volume data branch logs warning and skips saving
    data_storage = DataStorage(populated_ctx.wsp.dirs.market_data)
    t0 = Time.from_str("2025-06-01 00:00")
    zero_df = pl.DataFrame(
        [
            {
                "datetime": str(t0),
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.5,
                "volume": 0.0,
                "timestamp": t0.ts,
            }
        ],
        schema=Schema.BAR,
    )
    data_storage.save_file(
        DataKey(
            Provider.BYBIT,
            btcusdt.PERPETUAL_IID,
            MarketData.BAR_5M,
            Year(2025),
        ),
        zero_df,
    )
    profiler.run([asset], [TimeFrame.M5], [BarFeat.RANGE])
    with pytest.raises(FileNotFoundError):
        profiler.summary(asset, TimeFrame.M5)
