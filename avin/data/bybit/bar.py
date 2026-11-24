# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from pybit.unified_trading import HTTP

import avin.data.bybit.mapper as mapper
from avin.domain.data.bar_pack import BarPack
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame

log = logging.getLogger(__name__)

_MAX_LIMIT = 1000


class BybitBar:
    def __init__(self) -> None:
        self._session = HTTP(testnet=False)

    def fetch_bars(
        self, i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        log.debug(f"Bybit fetching {i.iid} {tf} bars {tr}")

        raw_bars = self._fetch_raw_bars(
            category=mapper.to_bybit_category(i.category),
            symbol=i.ticker.value,
            interval=mapper.to_bybit_interval(tf),
            start_ms=mapper.to_bybit_ms(tr.begin),
            end_ms=mapper.to_bybit_ms(tr.end) - 1,
        )

        bars = [mapper.to_bar(item) for item in raw_bars]
        pack = BarPack(i, tf, tr, bars)

        return pack

    def _fetch_raw_bars(
        self,
        category: str,
        symbol: str,
        interval: str,
        start_ms: int,
        end_ms: int,
    ) -> list[list[str]]:
        raw_bars: list[list[str]] = []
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

            raw_bars.extend(batch)

            # oldest_raw_bar = [ts_millisecond, o, h, l, c, vol, val]
            oldest_raw_bar = batch[-1]
            oldest_ms = int(oldest_raw_bar[0])
            if oldest_ms <= start_ms:
                break

            current_end = oldest_ms - 1

        raw_bars.reverse()
        return raw_bars
