# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from pathlib import Path


class MarketDataStorage:
    def __init__(self, root: Path) -> None:
        self._root = root
