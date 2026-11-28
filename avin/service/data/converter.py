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
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year
from avin.service.data.df import bars_from_df, bars_to_df
from avin.service.data.result import DataConvertResult
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey


class DataConverter:
    def __init__(
        self,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instrument_service = instrument_service

    def convert(
        self,
        provider: Provider,
        iid: InstrumentId,
        source: MarketData,
        target: MarketData,
        year: Year | None = None,
    ) -> DataConvertResult:
        if not self.can_convert(source, target):
            raise ValueError(f"Cannot convert {source} to {target}")

        i = self._instrument_service.get_instrument(provider, iid)

        if year is not None:
            src_key = DataKey(provider, iid, source, year)
            years = [year] if self._storage.is_exist(src_key) else []
        else:
            md_key = DataKey(provider, iid, source)
            years = self._storage.available_years(md_key)

        if not years:
            return DataConvertResult(i, source, target, ())

        if source.is_bar and target.is_bar:
            return self._convert_bars(i, source, target, years)
        if source.is_tick:
            return self._convert_ticks(i, source, target, years)

        raise NotImplementedError(
            f"Conversion from {source} to {target} is not implemented"
        )

    @classmethod
    def can_convert(cls, source: MarketData, target: MarketData) -> bool:
        if source is target:
            return False

        if source.is_bar and target.is_bar:
            if source is MarketData.BAR_MONTH:
                return False
            if target is MarketData.BAR_MONTH:
                return source.to_tf() <= TimeFrame.DAY
            return target.to_tf().seconds % source.to_tf().seconds == 0

        return False

    def _convert_bars(
        self,
        i: InstrumentInfo,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        in_tf = source.to_tf()
        out_tf = target.to_tf()

        converted: list[tuple[Year, int]] = []
        for y in years:
            src_key = DataKey(i.provider, i.iid, source, y)
            bars = bars_from_df(self._storage.load(src_key))
            out_bars = _convert_bars(bars, in_tf, out_tf)

            dst_key = DataKey(i.provider, i.iid, target, y)
            self._storage.save(dst_key, bars_to_df(out_bars))
            converted.append((y, len(out_bars)))

        return DataConvertResult(i, source, target, tuple(converted))

    def _convert_ticks(
        self,
        i: InstrumentInfo,
        source: MarketData,
        target: MarketData,
        years: list[Year],
    ) -> DataConvertResult:
        raise NotImplementedError("Ticks conversion is not implemented yet")


def _convert_bars(
    bars: Iterable[Bar],
    in_tf: TimeFrame,
    out_tf: TimeFrame,
) -> list[Bar]:
    raise NotImplementedError("Bar conversion is not implemented yet")


def _convert_ticks(
    ticks: Iterable[object],
    out_md: MarketData,
) -> list[object]:
    raise NotImplementedError("Tick conversion is not implemented yet")
