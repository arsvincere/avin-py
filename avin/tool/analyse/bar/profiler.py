# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from collections.abc import Sequence
from functools import lru_cache

import msgspec
import polars as pl
from avin.domain.asset.base_asset import BaseAsset
from avin.domain.chart.bar import Bar
from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.service.facade import Service
from avin.tool.analyse.bar.stat import BarFeat, BarReport, BarStat
from avin.tool.analyse.dist import Dist
from avin.tool.analyse.size import Size, SizeBins
from avin.tool.analyse.sz import Sz, SzBins

log = logging.getLogger(__name__)


class BarProfiler:
    def __init__(self, service: Service) -> None:
        self._service = service

    def run(
        self,
        assets: Sequence[BaseAsset],
        timeframes: Sequence[TimeFrame],
        feats: Sequence[BarFeat],
        decimals: int = 2,
        sig: int = 3,
    ) -> None:
        if not assets:
            raise ValueError("'assets' must not be empty")
        if not timeframes:
            raise ValueError("'timeframes' must not be empty")
        if not feats:
            raise ValueError("'feats' must not be empty")

        for asset in assets:
            for tf in timeframes:
                self._profile_one(asset, tf, feats, decimals, sig)

        self.clear_cache()

    def report(self, asset: BaseAsset, tf: TimeFrame) -> BarReport:
        return _cached_load_report(self._service, asset, tf)

    def dist(self, asset: BaseAsset, tf: TimeFrame, feat: BarFeat) -> Dist:
        return _cached_load_dist(self._service, asset, tf, feat)

    def size_bins(
        self, asset: BaseAsset, tf: TimeFrame, feat: BarFeat
    ) -> SizeBins:
        return _cached_load_size_bins(self._service, asset, tf, feat)

    def sz_bins(
        self, asset: BaseAsset, tf: TimeFrame, feat: BarFeat
    ) -> SzBins:
        return _load_sz_bins(self._service, asset, tf, feat)

    def size_of(
        self, asset: BaseAsset, tf: TimeFrame, bar: Bar, feat: BarFeat
    ) -> Size:
        bins = self.size_bins(asset, tf, feat)
        return bins.of(_bar_feat_value(bar, feat))

    def sz_of(
        self, asset: BaseAsset, tf: TimeFrame, bar: Bar, feat: BarFeat
    ) -> Sz:
        bins = self.sz_bins(asset, tf, feat)
        return bins.of(_bar_feat_value(bar, feat))

    @staticmethod
    def clear_cache() -> None:
        _cached_load_report.cache_clear()
        _cached_load_dist.cache_clear()
        _cached_load_size_bins.cache_clear()
        _load_sz_bins.cache_clear()

    def _profile_one(
        self,
        asset: BaseAsset,
        tf: TimeFrame,
        feats: Sequence[BarFeat],
        decimals: int,
        sig: int,
    ) -> None:
        # load bars df
        md = MarketData.from_tf(tf)
        tr = TimeRange(Time(0), Time.now())
        raw_df = self._service.data.load_df_range(asset.info, md, tr)
        raw_df = raw_df.filter(pl.col("volume") > 0)
        if raw_df.is_empty():
            log.warning(f"No bars with volume > 0 for {asset.iid} {tf}")
            return

        # report
        feat_df = BarStat.eval_features(
            raw_df, feats=feats, decimals=decimals, sig=sig
        )
        report = BarStat.eval_report(feat_df)
        self._service.analytics.save(
            asset.info,
            md,
            "bar.report",
            msgspec.to_builtins(report),
            DataKind.JSON,
        )

        # Dist, Size, Sz
        for feat in feats:
            dist_df = BarStat.eval_dist(feat_df, feat)
            dist = Dist.from_df(dist_df)
            size_bins = SizeBins.from_df(BarStat.eval_size_bins(dist_df))
            sz_bins = SzBins.from_df(BarStat.eval_sz_bins(dist_df))

            self._service.analytics.save(
                asset.info,
                md,
                f"bar.{feat}.dist",
                msgspec.msgpack.encode(dist),
                DataKind.BIN,
            )
            self._service.analytics.save(
                asset.info,
                md,
                f"bar.{feat}.size",
                msgspec.msgpack.encode(size_bins),
                DataKind.BIN,
            )
            self._service.analytics.save(
                asset.info,
                md,
                f"bar.{feat}.sz",
                msgspec.msgpack.encode(sz_bins),
                DataKind.BIN,
            )

        log.info(f"Profiled bars: {asset.iid} {tf} ({raw_df.height} bars)")


def _bar_feat_value(bar: Bar, feat: BarFeat) -> float:
    match feat:
        case BarFeat.RANGE:
            return (bar.h - bar.l) / bar.o * 100.0
        case BarFeat.BODY:
            return abs(bar.c - bar.o) / bar.o * 100.0
        case BarFeat.UPPER:
            return (bar.h - max(bar.o, bar.c)) / bar.o * 100.0
        case BarFeat.LOWER:
            return (min(bar.o, bar.c) - bar.l) / bar.o * 100.0
        case BarFeat.VOL:
            return bar.v
        case BarFeat.VAL:
            return bar.v * bar.c


@lru_cache(maxsize=256)
def _cached_load_report(
    service: Service, asset: BaseAsset, tf: TimeFrame
) -> BarReport:
    md = MarketData.from_tf(tf)
    raw = service.analytics.load(asset.info, md, "bar.report", DataKind.JSON)

    return msgspec.convert(raw, BarReport)


@lru_cache(maxsize=512)
def _cached_load_dist(
    service: Service, asset: BaseAsset, tf: TimeFrame, feat: BarFeat
) -> Dist:
    md = MarketData.from_tf(tf)
    raw = service.analytics.load(
        asset.info, md, f"bar.{feat}.dist", DataKind.BIN
    )
    assert isinstance(raw, bytes)

    return msgspec.msgpack.decode(raw, type=Dist)


@lru_cache(maxsize=512)
def _cached_load_size_bins(
    service: Service, asset: BaseAsset, tf: TimeFrame, feat: BarFeat
) -> SizeBins:
    md = MarketData.from_tf(tf)
    raw = service.analytics.load(
        asset.info, md, f"bar.{feat}.size", DataKind.BIN
    )
    assert isinstance(raw, bytes)

    return msgspec.msgpack.decode(raw, type=SizeBins)


@lru_cache(maxsize=512)
def _load_sz_bins(
    service: Service, asset: BaseAsset, tf: TimeFrame, feat: BarFeat
) -> SzBins:
    md = MarketData.from_tf(tf)
    raw = service.analytics.load(
        asset.info, md, f"bar.{feat}.sz", DataKind.BIN
    )
    assert isinstance(raw, bytes)

    return msgspec.msgpack.decode(raw, type=SzBins)
