# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.data.service import DataService
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.storage.facade import Storage
from avin.storage.instruments import InstrumentsStorage
from avin.workspace.workspace import Workspace


class Service:
    @classmethod
    def instruments(
        cls, storage: InstrumentsStorage | None = None
    ) -> InstrumentsService:
        if storage is None:
            storage = Storage.instrument(Workspace.get().dirs.instruments)

        return InstrumentsService(storage)

    @classmethod
    def data(
        cls,
        storage: DataStorage | None = None,
        instrument_service: InstrumentsService | None = None,
    ) -> DataService:
        if storage is None:
            storage = Storage.market_data(Workspace.get().dirs.market_data)

        if instrument_service is None:
            instrument_service = cls.instruments()

        return DataService(storage, instrument_service)
