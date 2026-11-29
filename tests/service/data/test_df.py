# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.time import Time
from avin.service.data.df import Schema, bars_from_df, bars_to_df


def test_bars_to_df_and_from_df_roundtrip() -> None:
    b1 = Bar(
        Time.from_str("2026-01-10 10:00"), 100.0, 110.0, 95.0, 105.0, 12.5
    )
    b2 = Bar(
        Time.from_str("2026-01-10 11:00"), 105.0, 115.0, 100.0, 102.0, 8.0
    )

    df = bars_to_df([b1, b2])

    assert df.schema == Schema.BAR
    assert len(df) == 2
    assert df["datetime"].to_list() == [
        "2026-01-10 10:00",
        "2026-01-10 11:00",
    ]
    assert df["timestamp"].to_list() == [b1.t.ts, b2.t.ts]

    restored = bars_from_df(df)
    assert restored == [b1, b2]


def test_bars_to_df_empty() -> None:
    df = bars_to_df([])
    assert df.schema == Schema.BAR
    assert len(df) == 0
    assert bars_from_df(df) == []


def test_bars_from_df_invalid_schema_raises_value_error() -> None:
    bad_df = pl.DataFrame({"timestamp": [1, 2], "close": [10.0, 20.0]})

    with pytest.raises(ValueError, match="Invalid BAR schema"):
        bars_from_df(bad_df)
