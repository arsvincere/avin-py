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


class Storage:
    @classmethod
    def instrument(cls, root: Path) -> InstrumentStorage:
        return InstrumentStorage(root)

    @classmethod
    def market_data(cls, root: Path) -> MarketDataStorage:
        return MarketDataStorage(root)
