# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import time
from collections.abc import Callable

import avin.data.bybit.mapper as mapper
from avin.data.bybit.bar import BybitBar
from avin.data.bybit.instrument import BybitInstrument
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame

log = logging.getLogger(__name__)

_MAX_ATTEMPTS = 3
_RETRY_DELAY_SEC = 10
_BYBIT_LAUNCH_TIME = Time.from_str("2018-03-01")
_BYBIT_SPOT_LAUNCH_TIME = Time.from_str("2021-07-01")


class BybitProvider:
    @classmethod
    def available_market_data(cls) -> set[MarketData]:
        return {
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            MarketData.BAR_15M,
            MarketData.BAR_1H,
            MarketData.BAR_4H,
            MarketData.BAR_DAY,
            MarketData.BAR_WEEK,
            MarketData.BAR_MONTH,
        }

    @classmethod
    def available_range(
        cls, i: InstrumentInfo, md: MarketData
    ) -> TimeRange | None:
        if not isinstance(i, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, got {type(i).__name__}"
            )
        if i.provider is not Provider.BYBIT:
            raise ValueError(f"Expected BYBIT instrument, got {i.provider}")
        if not isinstance(md, MarketData):
            raise TypeError(f"Expected MarketData, got {type(md).__name__}")
        if md not in cls.available_market_data():
            raise ValueError(f"Unsupported Bybit market data: {md}")

        begin = _first_available_time(i)
        if md.is_bar:
            end = md.to_tf().begin_frame(Time.now())
        else:
            end = Time.now()

        # инструмент только что залистился и ни один бар ещё не закрылся
        if begin >= end:
            return None

        return TimeRange(begin, end)

    @classmethod
    def fetch_instruments(cls) -> list[InstrumentPack]:
        result: list[InstrumentPack] = []
        bybit = BybitInstrument()
        tasks = (
            ("fetch Bybit crypto instruments", bybit.fetch_crypto),
            ("fetch Bybit perpetual instruments", bybit.fetch_perpetual),
        )

        for task, fetch in tasks:
            pack = _fetch_with_retry(task, fetch)
            result.append(pack)
            log.debug(f"Received {pack}")

        return result

    @classmethod
    def fetch_bars(
        cls, i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        if i.provider is not Provider.BYBIT:
            raise ValueError(f"Expected BYBIT instrument, got {i.provider}")

        if tr.is_empty():
            raise ValueError(f"Cannot fetch bars for empty time range: {tr}")

        bybit = BybitBar()
        task = f"fetch Bybit {i.iid} {tf} bars {tr}"
        pack = _fetch_with_retry(task, bybit.fetch_bars, i, tf, tr)

        return pack


def _first_available_time(i: InstrumentInfo) -> Time:
    if i.category is Category.PERPETUAL:
        launch_ms = i.raw_info.get("launchTime")
        if launch_ms is not None and int(launch_ms) > 0:
            return mapper.from_bybit_time(launch_ms)
        return _BYBIT_LAUNCH_TIME

    return _BYBIT_SPOT_LAUNCH_TIME


def _fetch_with_retry[T, **P](
    task: str,
    fetch: Callable[P, T],
    *args: P.args,
    **kwargs: P.kwargs,
) -> T:
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            return fetch(*args, **kwargs)
        except Exception as err:
            log.error(
                f"Failed to {task} (attempt {attempt}/{_MAX_ATTEMPTS}): {err}"
            )
            if attempt < _MAX_ATTEMPTS:
                time.sleep(_RETRY_DELAY_SEC)

    raise RuntimeError(f"Failed to {task} after {_MAX_ATTEMPTS} attempts.")
