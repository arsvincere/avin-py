# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.chart.chart import Chart
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.service.data.df import bars_from_df
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class DataLoader:
    def __init__(
        self,
        info: InstrumentInfo,
        storage: DataStorage,
        default_bars_count: int,
    ) -> None:
        if not isinstance(info, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, got {type(info).__name__}"
            )

        if not isinstance(storage, DataStorage):
            raise TypeError(
                f"Expected DataStorage, got {type(storage).__name__}"
            )

        if not isinstance(default_bars_count, int) or isinstance(
            default_bars_count, bool
        ):
            raise TypeError(
                "Expected int for 'default_bars_count', "
                f"got {type(default_bars_count).__name__}"
            )

        if default_bars_count < 1:
            raise ValueError(
                f"'default_bars_count' must be >= 1, got {default_bars_count}"
            )

        self._info = info
        self._storage = storage
        self._default_bars_count = default_bars_count

    def load_chart(
        self, tf: TimeFrame, bars_count: int | None = None
    ) -> Chart:
        if bars_count is not None and bars_count < 1:
            raise ValueError(f"'bars_count' must be >= 1, got {bars_count}")

        count = self._default_bars_count if bars_count is None else bars_count

        md_key = DataKey(
            self._info.provider,
            self._info.iid,
            MarketData.from_tf(tf),
        )
        df = self._storage.load_last(md_key, count)
        if df is None:
            raise LookupError(f"No bars found for '{self._info.iid}' ({tf})")

        bars = bars_from_df(df)
        return Chart(self._info.iid, tf, bars)

    def load_chart_range(self, tf: TimeFrame, time_range: TimeRange) -> Chart:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        if not isinstance(time_range, TimeRange):
            raise TypeError(
                f"Expected TimeRange, got {type(time_range).__name__}"
            )

        md_key = DataKey(
            self._info.provider,
            self._info.iid,
            MarketData.from_tf(tf),
        )
        df = self._storage.load_range(md_key, time_range)
        if df is None:
            raise LookupError(
                f"No bars found for '{self._info.iid}' ({tf}) in {time_range}"
            )

        bars = bars_from_df(df)
        return Chart(self._info.iid, tf, bars)
