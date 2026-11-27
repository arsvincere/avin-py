# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

log = logging.getLogger(__name__)


class PruneStep:
    def __init__(self, storage: MarketDataStorage) -> None:
        self._storage = storage

    def plan(
        self, manifest: DataToml, prefix: MarketDataKey | None
    ) -> list[MarketDataKey]:
        if prefix is not None and prefix.is_file:
            keys = [prefix] if self._storage.is_exist(prefix) else []
        else:
            keys = self._storage.keys(prefix)

        result: list[MarketDataKey] = []
        for key in keys:
            assert key.iid is not None
            assert key.md is not None
            assert key.year is not None
            if not manifest.is_allowed(
                key.provider, key.iid, key.md, key.year
            ):
                result.append(key)

        return result

    def apply(self, keys: list[MarketDataKey]) -> list[MarketDataKey]:
        done: list[MarketDataKey] = []
        for key in keys:
            try:
                self._storage.delete(key)
            except OSError as err:
                log.error(f"Failed to delete {key}: {err}")
                continue
            done.append(key)

        return done
