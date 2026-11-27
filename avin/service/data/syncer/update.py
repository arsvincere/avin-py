# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.domain.data.market_data import MarketData
from avin.domain.time import Time
from avin.service.data.syncer.target import ManifestTargets
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class UpdateStep:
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
        if force:
            return []

        now = Time.now()
        result: list[MarketDataKey] = []

        for target in self._targets.native(manifest, prefix):
            if not self._storage.is_exist(target.key):
                continue

            md_key = MarketDataKey(
                target.info.provider, target.info.iid, target.md
            )
            last_t = self._storage.last_time(md_key)
            if last_t is None:
                continue

            next_begin, end = _update_bounds(target.md, last_t, now)
            y_end = min(target.year.time_range().end, end)
            if next_begin < y_end:
                result.append(target.key)

        return result

    def apply(self, keys: list[MarketDataKey]) -> list[MarketDataKey]:
        md_keys: list[MarketDataKey] = []
        seen: set[MarketDataKey] = set()
        for key in keys:
            md_key = MarketDataKey(key.provider, key.iid, key.md)
            if md_key not in seen:
                seen.add(md_key)
                md_keys.append(md_key)

        done: list[MarketDataKey] = []
        for md_key in md_keys:
            assert md_key.md is not None
            res = self._service.update(md_key)
            done.extend(
                MarketDataKey(
                    p.instrument.provider, p.instrument.iid, md_key.md, p.year
                )
                for p in res.packs
            )

        return done


def _update_bounds(
    md: MarketData, last_t: Time, now: Time
) -> tuple[Time, Time]:
    if md.is_bar:
        tf = md.to_tf()
        return tf.end_frame(last_t), tf.begin_frame(now)
    return Time(last_t.ts + 1), now
