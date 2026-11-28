# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

import polars as pl

from avin.domain.chart.bar import Bar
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


def bars_to_df(bars: Iterable[Bar]) -> pl.DataFrame:
    datetimes: list[str] = []
    opens: list[float] = []
    highs: list[float] = []
    lows: list[float] = []
    closes: list[float] = []
    volumes: list[float] = []
    timestamps: list[int] = []

    for bar in bars:
        datetimes.append(str(bar.t))
        opens.append(bar.o)
        highs.append(bar.h)
        lows.append(bar.l)
        closes.append(bar.c)
        volumes.append(bar.v)
        timestamps.append(bar.t.ts)

    return pl.DataFrame(
        {
            "datetime": datetimes,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
            "timestamp": timestamps,
        },
        schema=Schema.BAR,
    )


def bars_from_df(df: pl.DataFrame) -> list[Bar]:
    if df.schema != Schema.BAR:
        raise ValueError(
            f"Invalid BAR schema: expected {Schema.BAR}, got {df.schema}"
        )

    rows = df.select(
        "open", "high", "low", "close", "volume", "timestamp"
    ).iter_rows()

    return [Bar(Time(ts), o, h, l, c, v) for (o, h, l, c, v, ts) in rows]
