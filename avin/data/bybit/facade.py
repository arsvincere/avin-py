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

from avin.data.bybit.bar import BybitBar
from avin.data.bybit.instrument import BybitInstrument
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame

log = logging.getLogger(__name__)

_MAX_ATTEMPTS = 3
_RETRY_DELAY_SEC = 10


class BybitProvider:
    @classmethod
    def available_market_data(cls) -> list[MarketData]: ...

    @classmethod
    def fetch_instruments(cls) -> list[InstrumentPack]:
        result: list[InstrumentPack] = []
        bybit = BybitInstrument()
        fetch_methods = (
            bybit.fetch_crypto,
            bybit.fetch_perpetual,
        )

        for fetch in fetch_methods:
            pack = _fetch_with_retry(fetch)
            if pack is not None:
                result.append(pack)
                log.debug(f"Received {pack}")

        return result

    @classmethod
    def fetch_bars(
        cls, i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        if i.provider is not DataProvider.BYBIT:
            raise ValueError(f"Expected BYBIT instrument, got {i.provider}")

        if tr.is_empty():
            return BarPack(i, tf, tr, ())

        bybit = BybitBar()

        return bybit.fetch_bars(i, tf, tr)


def _fetch_with_retry(
    fetch: Callable[[], InstrumentPack | None],
) -> InstrumentPack | None:
    for attempt in range(1, _MAX_ATTEMPTS + 1):
        try:
            return fetch()
        except Exception as err:
            log.error(f"Attempt {attempt}/{_MAX_ATTEMPTS} failed: {err}")
            if attempt < _MAX_ATTEMPTS:
                time.sleep(_RETRY_DELAY_SEC)

    return None
