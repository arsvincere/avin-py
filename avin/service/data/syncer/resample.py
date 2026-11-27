# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.bar_pack import BarPack
from avin.service.data.codec import bars_from_df, bars_to_df
from avin.service.data.resampler import Resampler
from avin.service.data.syncer.target import DerivedTarget, ManifestTargets
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml


class ResampleStep:
    def __init__(
        self,
        storage: MarketDataStorage,
        targets: ManifestTargets,
    ) -> None:
        self._storage = storage
        self._targets = targets

    def plan(
        self,
        manifest: DataToml,
        prefix: MarketDataKey | None,
        force: bool,
    ) -> list[DerivedTarget]:
        return [
            target
            for target in self._targets.derived(manifest, prefix)
            if force or not self._storage.is_exist(target.key)
        ]

    def apply(self, targets: list[DerivedTarget]) -> list[MarketDataKey]:
        done: list[MarketDataKey] = []
        for target in targets:
            df = self._storage.load(target.source_key)
            bars = bars_from_df(df)
            out_bars = Resampler.resample_bars(
                bars, target.source_md.to_tf(), target.target_md.to_tf()
            )
            pack = BarPack(
                target.info,
                target.target_md.to_tf(),
                target.year.time_range(),
                out_bars,
            )
            self._storage.save(target.key, bars_to_df(pack))
            done.append(target.key)

        return done
