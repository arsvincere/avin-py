# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Protocol

from avin.domain.chart.chart import Chart
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame


class Loader(Protocol):
    def load_chart(
        self, tf: TimeFrame, bars_count: int | None = None
    ) -> Chart: ...

    def load_chart_range(
        self, tf: TimeFrame, time_range: TimeRange
    ) -> Chart: ...
