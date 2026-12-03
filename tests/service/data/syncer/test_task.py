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
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.storage.data_key import DataKey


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


def test_task_keys() -> None:
    inst = _instrument()
    iid = inst.iid

    dl = DownloadTask(inst, MarketData.BAR_1M, Year(2025))
    assert dl.key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_1M, Year(2025)
    )

    upd = UpdateTask(inst, MarketData.BAR_1H)
    assert upd.md_key == DataKey(Provider.BYBIT, iid, MarketData.BAR_1H)

    conv = ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025))
    assert conv.source_key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_1M, Year(2025)
    )
    assert conv.target_key == DataKey(
        Provider.BYBIT, iid, MarketData.BAR_5M, Year(2025)
    )
