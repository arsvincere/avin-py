# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
import polars as pl
from avin.analyse.dist import Dist
from avin.analyse.size import SizeBins
from avin.analyse.sz import SzBins
from avin.domain.time import Time

BAR_FEATS: tuple[str, ...] = ("range", "val")

_DAY_NS = 86_400_000_000_000
_WEEK_NS = 7 * _DAY_NS
_MONTH_NS = 30 * _DAY_NS
_YEAR_NS = 365 * _DAY_NS
_YEAR5_NS = 5 * _YEAR_NS


class FeatSummary(msgspec.Struct, frozen=True):
    min: float
    max: float
    avg: float
    median: float
    mode: float


class BarSummary(msgspec.Struct, frozen=True):
    count: int
    begin: Time
    end: Time
    range: FeatSummary
    val: FeatSummary


class BarReport(msgspec.Struct, frozen=True):
    y5: BarSummary | None
    y1: BarSummary | None
    m1: BarSummary | None
    w1: BarSummary | None
    h24: BarSummary | None


class BarStat:
    @staticmethod
    def eval_features(df: pl.DataFrame, decimals: int = 2) -> pl.DataFrame:
        o = pl.col("open")
        h = pl.col("high")
        l = pl.col("low")
        c = pl.col("close")
        v = pl.col("volume")

        return df.select(
            pl.col("timestamp"),
            ((h - l) / o * 100.0).round(decimals).alias("range"),
            (((v * c) / 1000.0).round(0) * 1000.0).alias("val"),
        )

    @staticmethod
    def eval_dist(feat_df: pl.DataFrame, feat: str) -> pl.DataFrame:
        return Dist.eval(feat_df[feat])

    @staticmethod
    def eval_size_bins(dist_df: pl.DataFrame) -> pl.DataFrame:
        return SizeBins.eval(dist_df)

    @staticmethod
    def eval_sz_bins(dist_df: pl.DataFrame) -> pl.DataFrame:
        return SzBins.eval(dist_df)

    @staticmethod
    def eval_summary(feat_df: pl.DataFrame) -> BarSummary | None:
        if feat_df.is_empty():
            return None

        ts_col = feat_df["timestamp"]
        return BarSummary(
            count=feat_df.height,
            begin=Time(int(ts_col[0])),
            end=Time(int(ts_col[-1])),
            range=_eval_feat_summary(feat_df["range"]),
            val=_eval_feat_summary(feat_df["val"]),
        )

    @staticmethod
    def eval_report(feat_df: pl.DataFrame) -> BarReport:
        if feat_df.is_empty():
            return BarReport(y5=None, y1=None, m1=None, w1=None, h24=None)

        end_ts = int(feat_df["timestamp"][-1])

        y5_df = feat_df.filter(pl.col("timestamp") >= end_ts - _YEAR5_NS)
        y1_df = y5_df.filter(pl.col("timestamp") >= end_ts - _YEAR_NS)
        m1_df = y1_df.filter(pl.col("timestamp") >= end_ts - _MONTH_NS)
        w1_df = m1_df.filter(pl.col("timestamp") >= end_ts - _WEEK_NS)
        h24_df = w1_df.filter(pl.col("timestamp") >= end_ts - _DAY_NS)

        return BarReport(
            y5=BarStat.eval_summary(y5_df),
            y1=BarStat.eval_summary(y1_df),
            m1=BarStat.eval_summary(m1_df),
            w1=BarStat.eval_summary(w1_df),
            h24=BarStat.eval_summary(h24_df),
        )


def _eval_feat_summary(series: pl.Series) -> FeatSummary:
    mode_val = float(series.mode().mean())  # type: ignore[arg-type]
    return FeatSummary(
        min=float(series.min()),  # type: ignore[arg-type]
        max=float(series.max()),  # type: ignore[arg-type]
        avg=float(series.mean()),  # type: ignore[arg-type]
        median=float(series.median()),  # type: ignore[arg-type]
        mode=mode_val,
    )
