# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.year import Year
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
