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

from avin.data.bybit.instrument import BybitInstrument
from avin.domain.data.instrument_pack import InstrumentPack

log = logging.getLogger(__name__)

_MAX_ATTEMPTS = 3
_RETRY_DELAY_SEC = 10


class BybitProvider:
    @classmethod
    def fetch_instruments(cls) -> list[InstrumentPack]:
        result: list[InstrumentPack] = []
        bybit = BybitInstrument()
        fetch_methods = (
            bybit.fetch_crypto,
            bybit.fetch_perpetual,
        )

        for fetch in fetch_methods:
            pack = _fetch_instruments_with_retry(fetch)
            if pack is not None:
                result.append(pack)
                log.info(f"Received {pack}")

        return result


def _fetch_instruments_with_retry(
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
