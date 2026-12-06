# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

from avin.domain.chart.bar import Bar
from avin.domain.id import Id
from avin.domain.time.timeframe import TimeFrame

if TYPE_CHECKING:
    from avin.domain.asset.asset import AnyAsset
    from avin.domain.chart.chart import Chart


class ChartIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    def on_new_bar(self, chart: Chart, bar: Bar) -> None: ...

    def on_upd_bar(self, chart: Chart, bar: Bar) -> None: ...

    def on_backfill(self, chart: Chart) -> None: ...


class AssetIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    def on_new_bar(
        self, asset: AnyAsset, tf: TimeFrame, bar: Bar
    ) -> None: ...

    def on_upd_bar(
        self, asset: AnyAsset, tf: TimeFrame, bar: Bar
    ) -> None: ...

    def on_backfill(self, asset: AnyAsset, tf: TimeFrame) -> None: ...
