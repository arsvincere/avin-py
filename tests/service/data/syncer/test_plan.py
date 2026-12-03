# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.syncer.plan as plan_mod
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.service.data.df import bars_to_df
from avin.service.data.syncer.plan import SyncPlan
from avin.service.data.syncer.task import (
    ConvertTask,
    DownloadTask,
    UpdateTask,
)
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.workspace.data_toml import DataToml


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


def _bar(ts_str: str) -> Bar:
    return Bar(Time.from_str(ts_str), 100.0, 105.0, 95.0, 102.0, 1.0)


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path / "data")


@pytest.fixture
def inst_service() -> MagicMock:
    svc = MagicMock()
    svc.get_instrument.return_value = _instrument()
    return svc


def _write_manifest(tmp_path: Path, body: str) -> DataToml:
    path = tmp_path / "data.toml"
    path.write_text(body, encoding="utf-8")
    return DataToml(path)


def test_plan_unsupported_market_data_raises_value_error(
    tmp_path: Path,
    storage: DataStorage,
    inst_service: MagicMock,
) -> None:
    manifest = _write_manifest(
        tmp_path,
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
ticks_first_year = 2025
data = ["tick"]
""",
    )

    with pytest.raises(ValueError, match="not supported by provider"):
        SyncPlan(manifest, storage, inst_service)


def test_plan_initial_download_and_convert_and_status_result(
    tmp_path: Path,
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = Time.from_str("2026-02-01 12:30")
    monkeypatch.setattr(plan_mod.Time, "now", lambda: now)

    avail = TimeRange(
        Time.from_str("2025-01-01 00:00"),
        Time.from_str("2026-02-01 12:00"),
    )
    monkeypatch.setattr(
        plan_mod.DataProvider, "available_range", lambda i, md: avail
    )

    manifest = _write_manifest(
        tmp_path,
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
bars_first_year = 2025
data = ["bar_1m"]

[bybit.convert]
bar_1m = "bar_5m"
""",
    )

    plan = SyncPlan(manifest, storage, inst_service)
    inst = _instrument()

    assert plan.download_tasks == (
        DownloadTask(inst, MarketData.BAR_1M, Year(2025)),
        DownloadTask(inst, MarketData.BAR_1M, Year(2026)),
    )
    assert plan.update_tasks == ()
    assert plan.convert_tasks == (
        ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)),
        ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2026)),
    )

    status_res = plan.to_status_result()
    assert status_res.is_status is True
    assert status_res.total == 4


def test_plan_update_and_convert_staleness_and_force(
    tmp_path: Path,
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = Time.from_str("2025-06-01 12:30")
    monkeypatch.setattr(plan_mod.Time, "now", lambda: now)

    avail = TimeRange(
        Time.from_str("2025-01-01 00:00"),
        Time.from_str("2025-06-01 12:00"),
    )
    monkeypatch.setattr(
        plan_mod.DataProvider, "available_range", lambda i, md: avail
    )

    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    src_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1M, Year(2025))
    dst_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_5M, Year(2025))
    # Исходник на 12:12, цель на 12:05 ->
    # нужно обновить BAR_1M и переконвертировать BAR_5M
    storage.save_file(src_key, bars_to_df([_bar("2025-06-01 12:12")]))
    storage.save_file(dst_key, bars_to_df([_bar("2025-06-01 12:05")]))

    manifest = _write_manifest(
        tmp_path,
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
bars_first_year = 2025
data = ["bar_1m"]

[bybit.convert]
bar_1m = "bar_5m"
""",
    )

    plan = SyncPlan(manifest, storage, inst_service, force=False)
    inst = _instrument()
    assert plan.download_tasks == ()
    assert plan.update_tasks == (UpdateTask(inst, MarketData.BAR_1M),)
    assert plan.convert_tasks == (
        ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)),
    )

    # При force=True: планируются DownloadTask и ConvertTask,
    # а UpdateTask не нужен
    force_plan = SyncPlan(manifest, storage, inst_service, force=True)
    assert force_plan.download_tasks == (
        DownloadTask(inst, MarketData.BAR_1M, Year(2025)),
    )
    assert force_plan.update_tasks == ()
    assert force_plan.convert_tasks == (
        ConvertTask(inst, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)),
    )


def test_plan_up_to_date_and_ticks_and_none_available_range(
    tmp_path: Path,
    storage: DataStorage,
    inst_service: MagicMock,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = Time.from_str("2025-06-01 12:00:30")
    monkeypatch.setattr(plan_mod.Time, "now", lambda: now)

    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    src_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1M, Year(2025))
    dst_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_5M, Year(2025))
    tick_key = DataKey(Provider.BYBIT, iid, MarketData.TICK, Year(2025))

    storage.save_file(src_key, bars_to_df([_bar("2025-06-01 12:00")]))
    storage.save_file(dst_key, bars_to_df([_bar("2025-06-01 12:00")]))
    storage.save_file(tick_key, bars_to_df([_bar("2025-06-01 11:59")]))

    monkeypatch.setattr(
        plan_mod.DataProvider,
        "available_market_data",
        lambda p: {MarketData.BAR_1M, MarketData.TICK},
    )

    def fake_range(i: InstrumentInfo, md: MarketData) -> TimeRange | None:
        if md is MarketData.TICK:
            return TimeRange(Time.from_str("2025-01-01"), now)
        return TimeRange(
            Time.from_str("2025-01-01"), Time.from_str("2025-06-01 12:00")
        )

    monkeypatch.setattr(plan_mod.DataProvider, "available_range", fake_range)

    manifest = _write_manifest(
        tmp_path,
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
bars_first_year = 2025
ticks_first_year = 2025
data = ["bar_1m", "tick"]

[bybit.convert]
bar_1m = "bar_5m"
""",
    )

    plan = SyncPlan(manifest, storage, inst_service)
    assert plan.download_tasks == ()
    assert plan.convert_tasks == ()
    assert plan.update_tasks == (UpdateTask(_instrument(), MarketData.TICK),)

    # Ветка available_range -> None
    monkeypatch.setattr(
        plan_mod.DataProvider, "available_range", lambda i, md: None
    )
    empty_plan = SyncPlan(manifest, storage, inst_service)
    assert empty_plan.download_tasks == ()
    assert empty_plan.update_tasks == (
        UpdateTask(_instrument(), MarketData.TICK),
    )
    assert empty_plan.convert_tasks == ()
