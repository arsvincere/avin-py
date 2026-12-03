# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.syncer.step as step_mod
import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.year import Year
from avin.service.data.syncer.step import (
    ConvertStep,
    DownloadStep,
    UpdateStep,
)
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


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path)


@pytest.fixture
def inst_service() -> MagicMock:
    return MagicMock()


def test_download_step(
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inst = _instrument()
    t1 = DownloadTask(inst, MarketData.BAR_1M, Year(2024))
    t2 = DownloadTask(inst, MarketData.BAR_1M, Year(2025))

    mock_dl = MagicMock()
    mock_dl.download.side_effect = [
        MagicMock(is_empty=False),
        MagicMock(is_empty=True),
    ]
    monkeypatch.setattr(step_mod, "DataDownloader", lambda s, i: mock_dl)

    step = DownloadStep(storage, inst_service)
    done = step.apply([t1, t2])

    assert done == [t1]
    assert mock_dl.download.call_count == 2


def test_update_step(
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inst = _instrument()
    t1 = UpdateTask(inst, MarketData.BAR_1M)
    t2 = UpdateTask(inst, MarketData.BAR_1H)

    mock_upd = MagicMock()
    mock_upd.update.side_effect = [
        MagicMock(is_empty=True),
        MagicMock(is_empty=False),
    ]
    monkeypatch.setattr(step_mod, "DataUpdater", lambda s, i: mock_upd)

    step = UpdateStep(storage, inst_service)
    done = step.apply([t1, t2])

    assert done == [t2]
    mock_upd.update.assert_any_call(t1.md_key)
    mock_upd.update.assert_any_call(t2.md_key)


def test_convert_step(
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inst = _instrument()
    t1 = ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2024))
    t2 = ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025))

    mock_conv = MagicMock()
    mock_conv.convert.side_effect = [
        MagicMock(is_empty=False),
        MagicMock(is_empty=True),
    ]
    monkeypatch.setattr(step_mod, "DataConverter", lambda s, i: mock_conv)

    step = ConvertStep(storage, inst_service)
    done = step.apply([t1, t2])

    assert done == [t1]
    assert mock_conv.convert.call_count == 2
