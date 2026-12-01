# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence
from enum import StrEnum

import msgspec
import polars as pl
from avin.domain.time import Time
from avin.tool.analyse.dist import Dist
from avin.tool.analyse.size import SizeBins
from avin.tool.analyse.sz import SzBins

_DAY_NS = 86_400_000_000_000
_WEEK_NS = 7 * _DAY_NS
_MONTH_NS = 30 * _DAY_NS
_YEAR_NS = 365 * _DAY_NS
_YEAR5_NS = 5 * _YEAR_NS


class BarFeat(StrEnum):
    RANGE = "range"
    BODY = "body"
    UPPER = "upper"
    LOWER = "lower"
    VOL = "vol"
    VAL = "val"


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
    feats: dict[BarFeat, FeatSummary]

    def __getitem__(self, feat: BarFeat) -> FeatSummary:
        return self.feats[feat]

    def get_feat(self, feat: BarFeat) -> FeatSummary | None:
        return self.feats.get(feat, None)


class BarReport(msgspec.Struct, frozen=True):
    y5: BarSummary | None
    y1: BarSummary | None
    m1: BarSummary | None
    w1: BarSummary | None
    h24: BarSummary | None


class BarStat:
    @staticmethod
    def eval_features(
        df: pl.DataFrame,
        feats: Sequence[BarFeat] | None = None,
        decimals: int = 2,
        sig: int = 3,
    ) -> pl.DataFrame:
        selected = tuple(feats) if feats is not None else tuple(BarFeat)
        exprs = [pl.col("timestamp")]
        for feat in selected:
            exprs.append(_feat_expr(feat, decimals, sig))

        return df.select(exprs)

    @staticmethod
    def eval_dist(feat_df: pl.DataFrame, feat: BarFeat) -> pl.DataFrame:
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
        feats = [BarFeat(c) for c in feat_df.columns if c != "timestamp"]
        summaries = {
            feat: _eval_feat_summary(feat_df[feat]) for feat in feats
        }
        return BarSummary(
            count=feat_df.height,
            begin=Time(int(ts_col[0])),
            end=Time(int(ts_col[-1])),
            feats=summaries,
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


def _round_sig_expr(expr: pl.Expr, sig: int) -> pl.Expr:
    power = (sig - 1 - expr.abs().log10().floor()).cast(pl.Int32)
    scale = pl.lit(10.0).pow(power)
    return (
        pl.when(expr == 0.0)
        .then(0.0)
        .otherwise((expr * scale).round(0) / scale)
    )


def _feat_expr(feat: BarFeat, decimals: int, sig: int) -> pl.Expr:
    o = pl.col("open")
    h = pl.col("high")
    l = pl.col("low")
    c = pl.col("close")
    v = pl.col("volume")

    match feat:
        case BarFeat.RANGE:
            return ((h - l) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.BODY:
            return ((c - o).abs() / o * 100.0).round(decimals).alias(feat)
        case BarFeat.UPPER:
            top = pl.max_horizontal(o, c)
            return ((h - top) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.LOWER:
            bot = pl.min_horizontal(o, c)
            return ((bot - l) / o * 100.0).round(decimals).alias(feat)
        case BarFeat.VOL:
            return _round_sig_expr(v, sig).alias(feat)
        case BarFeat.VAL:
            return _round_sig_expr(v * c, sig).alias(feat)


def _eval_feat_summary(series: pl.Series) -> FeatSummary:
    mode_val = float(series.mode().mean())  # type: ignore[arg-type]
    return FeatSummary(
        min=float(series.min()),  # type: ignore[arg-type]
        max=float(series.max()),  # type: ignore[arg-type]
        avg=float(series.mean()),  # type: ignore[arg-type]
        median=float(series.median()),  # type: ignore[arg-type]
        mode=mode_val,
    )
