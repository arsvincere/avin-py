# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.timeframe import TimeFrame


class Resampler:
    @classmethod
    def can_resample(cls, source: MarketData, target: MarketData) -> bool:
        if source is target:
            return False

        if source.is_bar and target.is_bar:
            if source is MarketData.BAR_MONTH:
                return False
            if target is MarketData.BAR_MONTH:
                return source.to_tf() <= TimeFrame.DAY
            return target.to_tf().seconds % source.to_tf().seconds == 0

        if source.is_tick:
            raise NotImplementedError(
                "Tick resampling is not implemented yet"
            )

        return False

    @classmethod
    def resample_bars(
        cls,
        bars: Iterable[Bar],
        in_tf: TimeFrame,
        out_tf: TimeFrame,
    ) -> list[Bar]:
        raise NotImplementedError("Bar resampling is not implemented yet")

    @classmethod
    def resample_ticks(
        cls,
        ticks: Iterable[object],
        out_md: MarketData,
    ) -> list[object]:
        raise NotImplementedError("Tick resampling is not implemented yet")
