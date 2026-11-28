# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import TYPE_CHECKING

from avin.service.data.syncer.convert import ConvertStep
from avin.service.data.syncer.download import DownloadStep
from avin.service.data.syncer.result import DataSyncResult, ManifestTasks
from avin.service.data.syncer.update import UpdateStep
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.workspace.data_toml import DataToml

if TYPE_CHECKING:
    from avin.service.data.service import DataService


class DataSyncer:
    def __init__(
        self,
        data_service: DataService,
        storage: DataStorage,
        instrument_service: InstrumentsService,
    ) -> None:
        self._tasks = ManifestTasks(instrument_service)
        self._download = DownloadStep(data_service, storage, self._tasks)
        self._update = UpdateStep(data_service, storage, self._tasks)
        self._convert = ConvertStep(data_service, storage, self._tasks)

    def sync(
        self,
        manifest: DataToml,
        force: bool,
        status: bool,
    ) -> DataSyncResult:
        self._tasks.validate(manifest)

        to_download = self._download.plan(manifest, force)
        to_update = self._update.plan(manifest, force)
        to_convert = self._convert.plan(manifest, force)

        if status:
            return DataSyncResult(
                downloaded=tuple(to_download),
                updated=tuple(to_update),
                converted=tuple(to_convert),
                is_status=True,
            )

        done_download = self._download.apply(to_download)
        done_update = self._update.apply(to_update)
        done_convert = self._convert.apply(to_convert)

        return DataSyncResult(
            downloaded=tuple(done_download),
            updated=tuple(done_update),
            converted=tuple(done_convert),
            is_status=False,
        )
