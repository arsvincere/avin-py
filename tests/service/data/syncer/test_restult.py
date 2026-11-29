# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.domain.year import Year
from avin.service.data.syncer.result import DataSyncResult
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)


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


def test_sync_result_empty() -> None:
    res = DataSyncResult((), (), ())
    assert res.is_empty
    assert res.total == 0
    assert res.report() == "Everything is up to date."


def test_sync_result_status_and_applied_reports() -> None:
    inst = _instrument()
    dl = (DownloadTask(inst, MarketData.BAR_1M, Year(2025)),)
    upd = (UpdateTask(inst, MarketData.BAR_1H),)
    conv = (
        ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)),
    )

    status_res = DataSyncResult(dl, upd, conv, is_status=True)
    assert not status_res.is_empty
    assert status_res.total == 3
    status_report = status_res.report()
    assert "To download" in status_report
    assert "To update" in status_report
    assert "To convert" in status_report
    assert "Total planned:" in status_report
    assert "3 tasks" in status_report

    applied_res = DataSyncResult(dl, upd, conv, is_status=False)
    applied_report = applied_res.report()
    assert "Downloaded" in applied_report
    assert "Updated" in applied_report
    assert "Converted" in applied_report
    assert "Total synced:" in applied_report
    assert "3 tasks" in applied_report


def test_sync_result_validation() -> None:
    inst = _instrument()
    dl_task = DownloadTask(inst, MarketData.BAR_1M, Year(2025))

    with pytest.raises(TypeError, match="Expected tuple for 'downloaded'"):
        DataSyncResult([], (), ())  # type: ignore[arg-type]

    with pytest.raises(
        TypeError, match="Expected DownloadTask in 'downloaded'"
    ):
        DataSyncResult(("bad",), (), ())  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected UpdateTask in 'updated'"):
        DataSyncResult((), (dl_task,), ())  # type: ignore[arg-type]

    with pytest.raises(
        TypeError, match="Expected ConvertTask in 'converted'"
    ):
        DataSyncResult((), (), (dl_task,))  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected bool for 'is_status'"):
        DataSyncResult((), (), (), is_status="yes")  # type: ignore[arg-type]
