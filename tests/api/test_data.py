# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl
import pytest
from avin.api.data import Data
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.runtime.context import Context
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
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


def test_load_df_variants(populated_ctx: Context) -> None:
    iid = "BYBIT.PERPETUAL.BTCUSDT"

    df_all = Data.load_df(iid, MarketData.BAR_1H)
    assert isinstance(df_all, pl.DataFrame)
    assert len(df_all) == 168

    df_year = Data.load_df(iid, MarketData.BAR_1H, time_range=Year(2025))
    assert len(df_year) == 168

    df_years = Data.load_df(
        iid, MarketData.BAR_1H, time_range=(Year(2025), Year(2025))
    )
    assert len(df_years) == 168

    t0 = Time.from_str("2025-06-02 00:00")
    t1 = Time.from_str("2025-06-02 06:00")
    df_tr = Data.load_df(iid, MarketData.BAR_1H, time_range=TimeRange(t0, t1))
    assert len(df_tr) == 6

    df_times = Data.load_df(iid, MarketData.BAR_1H, time_range=(t0, t1))
    assert len(df_times) == 6

    df_strs = Data.load_df(
        iid,
        MarketData.BAR_1H,
        time_range=("2025-06-02 00:00", "2025-06-02 06:00"),
    )
    assert len(df_strs) == 6

    with pytest.raises(ValueError, match="Unsupported time_range"):
        Data.load_df(iid, MarketData.BAR_1H, time_range="2025")  # type: ignore[arg-type]


def test_load_df_last_and_bars_methods(populated_ctx: Context) -> None:
    iid = btcusdt.PERPETUAL_IID

    df_last = Data.load_df_last(iid, MarketData.BAR_1H, rows_count=5)
    assert len(df_last) == 5

    bars_range = Data.load_bars(
        iid,
        TimeFrame.H1,
        time_range=("2025-06-02 00:00", "2025-06-02 04:00"),
        provider=Provider.BYBIT,
    )
    assert len(bars_range) == 4
    assert isinstance(bars_range[0], Bar)

    bars_last = Data.load_bars_last(
        iid, TimeFrame.H1, count=3, provider=Provider.BYBIT
    )
    assert len(bars_last) == 3
    assert isinstance(bars_last[0], Bar)
