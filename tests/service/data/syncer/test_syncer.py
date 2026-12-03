# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.syncer.syncer as syncer_mod
import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.year import Year
from avin.service.data.syncer.syncer import DataSyncer
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.storage.data import DataStorage


def _instrument() -> InstrumentInfo:
    return InstrumentInfo(
        provider=Provider.BYBIT,
        iid=InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        name="BTCUSDT",
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={},
    )


def test_syncer_status_and_execute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    storage = DataStorage(tmp_path)
    inst_service = MagicMock()
    manifest = MagicMock()

    inst = _instrument()
    dl_task = DownloadTask(inst, MarketData.BAR_1M, Year(2025))
    upd_task = UpdateTask(inst, MarketData.BAR_1H)
    conv_task = ConvertTask(
        inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)
    )

    fake_plan = MagicMock()
    fake_plan.download_tasks = (dl_task,)
    fake_plan.update_tasks = (upd_task,)
    fake_plan.convert_tasks = (conv_task,)
    status_res = MagicMock(is_status=True)
    fake_plan.to_status_result.return_value = status_res

    monkeypatch.setattr(
        syncer_mod, "SyncPlan", lambda m, s, i, force=False: fake_plan
    )

    mock_dl_step = MagicMock()
    mock_dl_step.apply.return_value = [dl_task]
    mock_upd_step = MagicMock()
    mock_upd_step.apply.return_value = [upd_task]
    mock_conv_step = MagicMock()
    mock_conv_step.apply.return_value = [conv_task]

    monkeypatch.setattr(syncer_mod, "DownloadStep", lambda s, i: mock_dl_step)
    monkeypatch.setattr(syncer_mod, "UpdateStep", lambda s, i: mock_upd_step)
    monkeypatch.setattr(
        syncer_mod, "ConvertStep", lambda s, i: mock_conv_step
    )

    syncer = DataSyncer(storage, inst_service)

    res_status = syncer.sync(manifest, force=False, status=True)
    assert res_status is status_res
    mock_dl_step.apply.assert_not_called()

    res_exec = syncer.sync(manifest, force=True, status=False)
    assert res_exec.is_status is False
    assert res_exec.downloaded == (dl_task,)
    assert res_exec.updated == (upd_task,)
    assert res_exec.converted == (conv_task,)
