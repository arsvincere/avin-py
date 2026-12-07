# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.service.data.syncer.plan import SyncPlan
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.step import (
    ConvertStep,
    DownloadStep,
    UpdateStep,
)
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.workspace.data.toml import DataToml


class DataSyncer:
    def __init__(
        self,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instrument_service = instrument_service
        self._download = DownloadStep(storage, instrument_service)
        self._update = UpdateStep(storage, instrument_service)
        self._convert = ConvertStep(storage, instrument_service)

    def sync(
        self,
        manifest: DataToml,
        force: bool,
        status: bool,
    ) -> DataSyncResult:
        plan = SyncPlan(
            manifest,
            self._storage,
            self._instrument_service,
            force=force,
        )
        if status:
            return plan.to_status_result()

        done_download = self._download.apply(plan.download_tasks)
        done_update = self._update.apply(plan.update_tasks)
        done_convert = self._convert.apply(plan.convert_tasks)

        return DataSyncResult(
            downloaded=tuple(done_download),
            updated=tuple(done_update),
            converted=tuple(done_convert),
            is_status=False,
        )
