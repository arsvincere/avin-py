# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from abc import ABC

from avin.domain.asset.loader import Loader
from avin.domain.chart.chart import Chart
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.ticker import Ticker
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame


class BaseAsset(ABC):
    def __init__(
        self,
        info: InstrumentInfo,
        loader: Loader | None = None,
    ) -> None:
        if type(self) is BaseAsset:
            raise TypeError("BaseAsset cannot be instantiated directly")

        if not isinstance(info, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, got {type(info).__name__}"
            )

        self._info = info
        self._loader = loader
        self._charts: dict[TimeFrame, Chart] = {}

    def __str__(self) -> str:
        return str(self._info.iid)

    @property
    def provider(self) -> Provider:
        return self._info.provider

    @property
    def iid(self) -> InstrumentId:
        return self._info.iid

    @property
    def exchange(self) -> Exchange:
        return self._info.exchange

    @property
    def category(self) -> Category:
        return self._info.category

    @property
    def ticker(self) -> Ticker:
        return self._info.ticker

    @property
    def name(self) -> str:
        return self._info.name

    @property
    def currency(self) -> str:
        return self._info.currency

    @property
    def price_step(self) -> Price:
        return self._info.price_step

    @property
    def quantity_step(self) -> Quantity:
        return self._info.quantity_step

    @property
    def charts(self) -> dict[TimeFrame, Chart]:
        return dict(self._charts)

    def info(self) -> InstrumentInfo:
        return self._info

    def round_price(self, price: Price) -> Price:
        return self._info.round_price(price)

    def round_quantity(self, quantity: Quantity) -> Quantity:
        return self._info.round_quantity(quantity)

    def has_chart(self, tf: TimeFrame) -> bool:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        return tf in self._charts

    def chart(self, tf: TimeFrame) -> Chart:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        existing = self._charts.get(tf)
        if existing is not None:
            return existing

        return self.load_chart(tf)

    def set_chart(self, chart: Chart) -> None:
        if not isinstance(chart, Chart):
            raise TypeError(f"Expected Chart, got {type(chart).__name__}")

        if chart.iid != self._info.iid:
            raise ValueError(
                f"Chart iid '{chart.iid}' does not match "
                f"asset iid '{self._info.iid}'"
            )

        self._charts[chart.tf] = chart

    def load_chart(
        self, tf: TimeFrame, bars_count: int | None = None
    ) -> Chart:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        if bars_count is not None:
            if not isinstance(bars_count, int) or isinstance(
                bars_count, bool
            ):
                raise TypeError(
                    f"Expected int for 'bars_count', "
                    f"got {type(bars_count).__name__}"
                )
            if bars_count < 1:
                raise ValueError(
                    f"'bars_count' must be >= 1, got {bars_count}"
                )

        if self._loader is None:
            raise RuntimeError(
                f"Loader is not attached to asset '{self._info.iid}'"
            )

        chart = self._loader.load_chart(tf, bars_count)
        self._charts[tf] = chart

        return chart

    def load_chart_range(self, tf: TimeFrame, time_range: TimeRange) -> Chart:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        if not isinstance(time_range, TimeRange):
            raise TypeError(
                f"Expected TimeRange, got {type(time_range).__name__}"
            )

        if self._loader is None:
            raise RuntimeError(
                f"Loader is not attached to asset '{self._info.iid}'"
            )

        chart = self._loader.load_chart_range(tf, time_range)
        self._charts[tf] = chart

        return chart
