# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.service.analytics.service import AnalyticsService
from avin.storage.analytics_storage import AnalyticsStorage
from tests._dataset import btcusdt


def test_analytics_service_save_load_is_exist_and_delete(
    tmp_path: Path,
) -> None:
    service = AnalyticsService(AnalyticsStorage(tmp_path))
    inst = btcusdt.PERPETUAL_INFO
    md = MarketData.BAR_1H

    assert not service.is_exist(inst)
    assert not service.is_exist(inst, md, "bar.summary", DataKind.JSON)

    # 1. DataFrame (parquet) with column projection on load
    df = pl.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
    service.save(inst, md, "bar.table", df, DataKind.DF)
    assert service.is_exist(inst, md, "bar.table", DataKind.DF)
    loaded_df = service.load(
        inst, md, "bar.table", DataKind.DF, columns=["a"]
    )
    assert isinstance(loaded_df, pl.DataFrame)
    assert loaded_df.columns == ["a"]
    assert loaded_df["a"].to_list() == [1, 2]

    # 2. JSON
    payload = {"count": 168, "tf": "1H"}
    service.save(inst, md, "bar.summary", payload, DataKind.JSON)
    loaded_json = service.load(inst, md, "bar.summary", DataKind.JSON)
    assert isinstance(loaded_json, dict)
    assert loaded_json == payload

    # 3. TEXT
    service.save(inst, md, "bar.report", "hello report", DataKind.TEXT)
    loaded_txt = service.load(inst, md, "bar.report", DataKind.TEXT)
    assert isinstance(loaded_txt, str)
    assert loaded_txt == "hello report"

    # 4. BIN
    raw_bytes = b"\x01\x02\x03\xff"
    service.save(inst, md, "bar.dist", raw_bytes, DataKind.BIN)
    loaded_bin = service.load(inst, md, "bar.dist", DataKind.BIN)
    assert isinstance(loaded_bin, bytes)
    assert loaded_bin == raw_bytes

    # Delete single artifact
    service.delete(inst, md, "bar.report", DataKind.TEXT)
    assert not service.is_exist(inst, md, "bar.report", DataKind.TEXT)
    assert service.is_exist(inst, md, "bar.dist", DataKind.BIN)

    # Delete whole instrument branch
    service.delete(inst)
    assert not service.is_exist(inst)
    assert not service.is_exist(inst, md, "bar.dist", DataKind.BIN)
