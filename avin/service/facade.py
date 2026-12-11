# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.analytics.service import AnalyticsService
from avin.service.data.service import DataService
from avin.service.instruments.service import InstrumentsService
from avin.service.terminal.service import TerminalService
from avin.service.watchlist.service import WatchlistService
from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.facade import Storage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.terminal import TerminalStorage
from avin.storage.watchlist import WatchlistStorage
from avin.workspace.root import Workspace


class Service:
    def __init__(
        self,
        wsp: Workspace | None = None,
        *,
        instruments_storage: InstrumentsStorage | None = None,
        data_storage: DataStorage | None = None,
        analytics_storage: AnalyticsStorage | None = None,
        watchlist_storage: WatchlistStorage | None = None,
        terminal_storage: TerminalStorage | None = None,
    ) -> None:
        if wsp is None and (
            instruments_storage is None
            or data_storage is None
            or analytics_storage is None
            or watchlist_storage is None
            or terminal_storage is None
        ):
            raise ValueError("Either 'wsp' or all storages must be provided")

        self._wsp = wsp

        self._instruments_storage = instruments_storage
        self._data_storage = data_storage
        self._analytics_storage = analytics_storage
        self._watchlist_storage = watchlist_storage
        self._terminal_storage = terminal_storage

        self._instruments: InstrumentsService | None = None
        self._data: DataService | None = None
        self._analytics: AnalyticsService | None = None
        self._watchlist: WatchlistService | None = None
        self._terminal: TerminalService | None = None

    @property
    def instruments(self) -> InstrumentsService:
        if self._instruments is None:
            storage = self._instruments_storage
            if storage is None:
                assert self._wsp is not None
                storage = Storage.instrument(self._wsp.dirs.instruments)
            self._instruments = InstrumentsService(storage)

        return self._instruments

    @property
    def data(self) -> DataService:
        if self._data is None:
            storage = self._data_storage
            if storage is None:
                assert self._wsp is not None
                storage = Storage.market_data(self._wsp.dirs.market_data)
            self._data = DataService(storage, self.instruments)

        return self._data

    @property
    def analytics(self) -> AnalyticsService:
        if self._analytics is None:
            storage = self._analytics_storage
            if storage is None:
                assert self._wsp is not None
                storage = Storage.analytics(self._wsp.dirs.analytics)
            self._analytics = AnalyticsService(storage)

        return self._analytics

    @property
    def watchlist(self) -> WatchlistService:
        if self._watchlist is None:
            storage = self._watchlist_storage
            if storage is None:
                assert self._wsp is not None
                storage = Storage.watchlist(self._wsp.dirs.watchlist)
            self._watchlist = WatchlistService(storage)

        return self._watchlist

    @property
    def terminal(self) -> TerminalService:
        if self._terminal is None:
            storage = self._terminal_storage
            if storage is None:
                assert self._wsp is not None
                storage = Storage.terminal(self._wsp.dirs.terminal)
            self._terminal = TerminalService(storage)

        return self._terminal
