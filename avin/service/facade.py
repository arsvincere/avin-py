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
    def __init__(
        self,
        ws: Workspace | None = None,
        *,
        instruments_storage: InstrumentsStorage | None = None,
        data_storage: DataStorage | None = None,
    ) -> None:
        if ws is not None and not isinstance(ws, Workspace):
            raise TypeError(f"Expected Workspace, got {type(ws).__name__}")

        if ws is None and (
            instruments_storage is None or data_storage is None
        ):
            raise ValueError("Either 'ws' or both storages must be provided")

        self._ws = ws
        self._instruments_storage = instruments_storage
        self._data_storage = data_storage
        self._instruments: InstrumentsService | None = None
        self._data: DataService | None = None

    @property
    def instruments(self) -> InstrumentsService:
        if self._instruments is None:
            storage = self._instruments_storage
            if storage is None:
                assert self._ws is not None
                storage = Storage.instrument(self._ws.dirs.instruments)
            self._instruments = InstrumentsService(storage)

        return self._instruments

    @property
    def data(self) -> DataService:
        if self._data is None:
            storage = self._data_storage
            if storage is None:
                assert self._ws is not None
                storage = Storage.market_data(self._ws.dirs.market_data)
            self._data = DataService(storage, self.instruments)

        return self._data
