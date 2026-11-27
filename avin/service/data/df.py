# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import polars as pl

from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.time import Time


class Schema:
    BAR = pl.Schema(
        {
            "datetime": pl.String,
            "open": pl.Float64,
            "high": pl.Float64,
            "low": pl.Float64,
            "close": pl.Float64,
            "volume": pl.Float64,
            "timestamp": pl.Int64,
        }
    )

    TICK = pl.Schema(
        {
            "datetime": pl.String,
            "side": pl.Int8,
            "price": pl.Float64,
            "quantity": pl.Float64,
            "value": pl.Float64,
            "timestamp": pl.Int64,
        }
    )


def bars_to_df(pack: BarPack) -> pl.DataFrame:
    if not isinstance(pack, BarPack):
        raise TypeError(f"Expected BarPack, got {type(pack).__name__}")

    rows = [
        {
            "datetime": str(bar.t),
            "open": bar.o,
            "high": bar.h,
            "low": bar.l,
            "close": bar.c,
            "volume": bar.v,
            "timestamp": bar.t.ts,
        }
        for bar in pack
    ]
    return pl.DataFrame(rows, schema=Schema.BAR)


def bars_from_df(df: pl.DataFrame) -> list[Bar]:
    if not isinstance(df, pl.DataFrame):
        raise TypeError(f"Expected pl.DataFrame, got {type(df).__name__}")

    if df.schema != Schema.BAR:
        raise ValueError(
            f"Invalid BAR schema: expected {Schema.BAR}, got {df.schema}"
        )

    return [
        Bar(
            t=Time(int(ts)),
            o=float(o),
            h=float(h),
            l=float(l),
            c=float(c),
            v=float(v),
        )
        for o, h, l, c, v, ts in df.select(  # noqa: E741
            "open", "high", "low", "close", "volume", "timestamp"
        ).iter_rows()
    ]
