# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import polars as pl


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
            "side": pl.String,
            "price": pl.Float64,
            "quantity": pl.Float64,
            "value": pl.Float64,
            "timestamp": pl.Int64,
        }
    )
