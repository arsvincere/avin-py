# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.instrument.service import InstrumentService
from avin.storage.facade import Storage
from avin.storage.instrument import InstrumentStorage


class Service:
    @classmethod
    def instrument(
        cls, storage: InstrumentStorage | None = None
    ) -> InstrumentService:
        storage = storage if storage is not None else Storage.instrument()

        return InstrumentService(storage)
