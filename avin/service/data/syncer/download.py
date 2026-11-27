# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.service.data.syncer.target import ManifestTargets
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class DownloadStep:
    def __init__(
        self,
        service: DataService,
        storage: MarketDataStorage,
        targets: ManifestTargets,
    ) -> None:
        self._service = service
        self._storage = storage
        self._targets = targets

    def plan(
        self,
        manifest: DataToml,
        prefix: MarketDataKey | None,
        force: bool,
    ) -> list[MarketDataKey]:
        return [
            target.key
            for target in self._targets.native(manifest, prefix)
            if force or not self._storage.is_exist(target.key)
        ]

    def apply(self, keys: list[MarketDataKey]) -> list[MarketDataKey]:
        done: list[MarketDataKey] = []
        for key in keys:
            assert key.iid is not None
            assert key.md is not None
            assert key.year is not None
            res = self._service.download(
                key.provider, key.iid, key.md, key.year
            )
            if not res.is_empty:
                done.append(key)

        return done
