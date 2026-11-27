# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.service.data.result import DataSyncResult
from avin.service.data.syncer.download import DownloadStep
from avin.service.data.syncer.prune import PruneStep
from avin.service.data.syncer.resample import ResampleStep
from avin.service.data.syncer.target import ManifestTargets
from avin.service.data.syncer.update import UpdateStep
from avin.service.instrument.service import InstrumentService
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class DataSyncer:
    def __init__(
        self,
        service: DataService,
        storage: MarketDataStorage,
        instrument_service: InstrumentService,
    ) -> None:
        from avin.service.data.service import DataService

        if not isinstance(service, DataService):
            raise TypeError(
                f"Expected DataService, got {type(service).__name__}"
            )
        if not isinstance(storage, MarketDataStorage):
            raise TypeError(
                f"Expected MarketDataStorage, got {type(storage).__name__}"
            )
        if not isinstance(instrument_service, InstrumentService):
            raise TypeError(
                f"Expected InstrumentService, "
                f"got {type(instrument_service).__name__}"
            )

        self._targets = ManifestTargets(instrument_service)

        self._prune = PruneStep(storage)
        self._download = DownloadStep(service, storage, self._targets)
        self._update = UpdateStep(service, storage, self._targets)
        self._resample = ResampleStep(storage, self._targets)

    def sync(
        self,
        manifest: DataToml,
        *,
        prefix: MarketDataKey | None = None,
        force: bool = False,
        status: bool = False,
    ) -> DataSyncResult:
        _check_sync_args(manifest, prefix, force, status)

        self._targets.validate(manifest, prefix)

        to_prune = self._prune.plan(manifest, prefix)
        to_download = self._download.plan(manifest, prefix, force)
        to_update = self._update.plan(manifest, prefix, force)
        to_resample = self._resample.plan(manifest, prefix, force)

        if status:
            return DataSyncResult(
                pruned=tuple(to_prune),
                downloaded=tuple(to_download),
                updated=tuple(to_update),
                resampled=tuple(t.key for t in to_resample),
                is_status=True,
            )

        done_pr = self._prune.apply(to_prune)
        done_dl = self._download.apply(to_download)
        done_upd = self._update.apply(to_update)
        done_rs = self._resample.apply(to_resample)

        return DataSyncResult(
            pruned=tuple(done_pr),
            downloaded=tuple(done_dl),
            updated=tuple(done_upd),
            resampled=tuple(done_rs),
            is_status=False,
        )


def _check_sync_args(
    manifest: object, prefix: object, force: object, status: object
) -> None:
    if not isinstance(manifest, DataToml):
        raise TypeError(f"Expected DataToml, got {type(manifest).__name__}")
    if prefix is not None and not isinstance(prefix, MarketDataKey):
        raise TypeError(
            f"Expected MarketDataKey, got {type(prefix).__name__}"
        )
    if not isinstance(force, bool):
        raise TypeError(
            f"Expected bool for 'force', got {type(force).__name__}"
        )
    if not isinstance(status, bool):
        raise TypeError(
            f"Expected bool for 'status', got {type(status).__name__}"
        )
