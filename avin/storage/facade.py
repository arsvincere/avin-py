# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

from avin.storage.instrument import InstrumentStorage
from avin.storage.market_data import MarketDataStorage
from avin.workspace import Workspace


class Storage:
    @classmethod
    def instrument(cls, root: Path | None = None) -> InstrumentStorage:
        if root is None:
            root = Workspace.get().dirs.instruments

        return InstrumentStorage(root)

    @classmethod
    def market_data(cls, root: Path | None = None) -> MarketDataStorage:
        if root is None:
            root = Workspace.get().dirs.market_data

        return MarketDataStorage(root)
