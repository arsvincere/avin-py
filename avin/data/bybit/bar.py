# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from pybit.unified_trading import HTTP

from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame

log = logging.getLogger(__name__)

_NANOS_PER_MS = 1_000_000
_MAX_LIMIT = 1000

_CATEGORY_MAP: dict[Category, str] = {
    Category.CRYPTO: "spot",
    Category.PERPETUAL: "linear",
}

_TF_MAP: dict[TimeFrame, str] = {
    TimeFrame.M1: "1",
    TimeFrame.M5: "5",
    TimeFrame.M15: "15",
    TimeFrame.H1: "60",
    TimeFrame.H4: "240",
    TimeFrame.DAY: "D",
    TimeFrame.WEEK: "W",
    TimeFrame.MONTH: "M",
}


class BybitBar:
    def __init__(self) -> None:
        self._session = HTTP(testnet=False)

    def fetch_bars(
        self, i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        if i.provider is not DataProvider.BYBIT:
            raise ValueError(f"Expected BYBIT instrument, got {i.provider}")

        bybit_category = _CATEGORY_MAP.get(i.category)
        if bybit_category is None:
            raise ValueError(f"Unsupported Bybit category: {i.category}")

        interval = _TF_MAP.get(tf)
        if interval is None:
            raise ValueError(f"Unsupported Bybit timeframe: {tf}")

        if tr.is_empty():
            return BarPack(i, tf, tr, ())

        raw_klines = self._fetch_raw_klines(
            category=bybit_category,
            symbol=i.ticker.value,
            interval=interval,
            start_ms=tr.begin.ts // _NANOS_PER_MS,
            end_ms=(tr.end.ts - 1) // _NANOS_PER_MS,
        )
        bars = _parse_raw_klines(raw_klines, tr)

        return BarPack(i, tf, tr, bars)

    def _fetch_raw_klines(
        self,
        category: str,
        symbol: str,
        interval: str,
        start_ms: int,
        end_ms: int,
    ) -> list[list[str]]:
        klines: list[list[str]] = []
        current_end = end_ms

        while current_end >= start_ms:
            params: dict[str, object] = {
                "category": category,
                "symbol": symbol,
                "interval": interval,
                "start": start_ms,
                "end": current_end,
                "limit": _MAX_LIMIT,
            }

            response = self._session.get_kline(**params)
            if not isinstance(response, dict):
                raise RuntimeError(
                    f"Unexpected Bybit response type: {type(response)}"
                )

            ret_code = response.get("retCode")
            if ret_code != 0:
                ret_msg = response.get("retMsg", "Unknown error")
                raise RuntimeError(f"Bybit API error ({ret_code}): {ret_msg}")

            result = response["result"]
            batch = result.get("list", [])
            if not batch:
                break

            klines.extend(batch)

            oldest_ms = int(batch[-1][0])
            if oldest_ms <= start_ms or len(batch) < _MAX_LIMIT:
                break

            current_end = oldest_ms - 1

        klines.reverse()
        return klines


def _parse_raw_klines(
    raw_klines: list[list[str]], tr: TimeRange
) -> list[Bar]:
    bars: list[Bar] = []

    for item in raw_klines:
        ts_ns = int(item[0]) * _NANOS_PER_MS
        bar_time = Time(ts_ns)
        if bar_time not in tr:
            continue

        if bars and bar_time == bars[-1].t:
            continue

        bar = Bar(
            t=bar_time,
            o=float(item[1]),
            h=float(item[2]),
            l=float(item[3]),
            c=float(item[4]),
            v=float(item[5]),
        )
        bars.append(bar)

    return bars
