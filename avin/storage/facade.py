# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

from avin.storage.data import DataStorage
from avin.storage.instruments import InstrumentsStorage


class Storage:
    @classmethod
    def instrument(cls, root: Path) -> InstrumentsStorage:
        return InstrumentsStorage(root)

    @classmethod
    def market_data(cls, root: Path) -> DataStorage:
        return DataStorage(root)
