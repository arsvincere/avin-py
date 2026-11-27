# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.data.service import DataService
from avin.service.instrument.service import InstrumentService
from avin.storage.facade import Storage
from avin.storage.instrument import InstrumentStorage
from avin.storage.market_data import MarketDataStorage
from avin.workspace.workspace import Workspace


class Service:
    @classmethod
    def instrument(
        cls, storage: InstrumentStorage | None = None
    ) -> InstrumentService:
        if storage is None:
            storage = Storage.instrument(Workspace.get().dirs.instruments)

        return InstrumentService(storage)

    @classmethod
    def data(
        cls,
        storage: MarketDataStorage | None = None,
        instrument_service: InstrumentService | None = None,
    ) -> DataService:
        if storage is None:
            storage = Storage.market_data(Workspace.get().dirs.market_data)

        if instrument_service is None:
            instrument_service = cls.instrument()

        return DataService(storage, instrument_service)
