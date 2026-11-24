# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.data.bybit.facade import BybitProvider
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.service.instrument.result import InstrumentCacheResult
from avin.storage import InstrumentKey
from avin.storage.instrument import InstrumentStorage


class InstrumentService:
    def __init__(self, storage: InstrumentStorage) -> None:
        self._storage = storage

    def cache(self, provider: DataProvider) -> InstrumentCacheResult:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        packs = _fetch_packs(provider)

        for pack in packs:
            key = InstrumentKey(pack.provider, pack.exchange, pack.category)
            self._storage.save(key, pack)

        return InstrumentCacheResult(provider, tuple(packs))


def _fetch_packs(provider: DataProvider) -> list[InstrumentPack]:
    match provider:
        case DataProvider.BYBIT:
            return BybitProvider.fetch_instruments()
        case DataProvider.TBANK:
            raise NotImplementedError(
                "T-Bank provider is not implemented yet"
            )
        case DataProvider.MOEXALGO:
            raise NotImplementedError(
                "MOEXALGO provider is not implemented yet"
            )
