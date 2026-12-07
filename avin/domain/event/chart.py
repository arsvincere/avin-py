# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import msgspec

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart


class ChartChanged(msgspec.Struct, frozen=True):
    chart: Chart


class ChartNewBar(msgspec.Struct, frozen=True):
    chart: Chart
    bar: Bar


class ChartUpdBar(msgspec.Struct, frozen=True):
    chart: Chart
    bar: Bar


class ChartBackFilled(msgspec.Struct, frozen=True):
    chart: Chart
    bars: Sequence[Bar]


type ChartEvent = ChartChanged | ChartNewBar | ChartUpdBar | ChartBackFilled
