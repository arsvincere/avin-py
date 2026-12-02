# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.instrument.watchlist import Watchlist
from avin.storage.watchlist import WatchlistStorage


class WatchlistService:
    def __init__(self, storage: WatchlistStorage) -> None:
        self._storage = storage

    def is_exist(self, name: str) -> bool:
        return self._storage.is_exist(name)

    def names(self) -> list[str]:
        return self._storage.names()

    def save(self, wl: Watchlist) -> None:
        self._storage.save(wl)

    def load(self, name: str) -> Watchlist:
        wl = self._storage.load(name)
        return Watchlist(name=wl.name, iids=wl.iids, service=self)

    def delete(self, name: str) -> None:
        self._storage.delete(name)
