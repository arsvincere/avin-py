# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.updater as updater_mod
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.df import bars_from_df, bars_to_df
from avin.service.data.updater import DataUpdater
from avin.storage.data import DataStorage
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


def _bar(ts_str: str) -> Bar:
    return Bar(Time.from_str(ts_str), 100.0, 105.0, 95.0, 102.0, 10.0)


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path)


@pytest.fixture
def updater(storage: DataStorage) -> DataUpdater:
    inst_service = MagicMock()
    inst_service.get_instrument.return_value = _instrument()
    return DataUpdater(storage, inst_service)


def test_update_skips_derived_and_up_to_date(
    storage: DataStorage,
    updater: DataUpdater,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    # Если таймфрейм BAR_10M не поддерживается Bybit напрямую -> пропуск
    derived_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_10M, Year(2025))
    storage.save_file(derived_key, bars_to_df([_bar("2025-12-31 22:00")]))

    # Нативный BAR_1H с последним баром 22:00 при now = 23:30 ->
    # begin == end == 23:00
    native_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    storage.save_file(native_key, bars_to_df([_bar("2025-12-31 22:00")]))

    now = Time.from_str("2025-12-31 23:30")
    monkeypatch.setattr(updater_mod.Time, "now", lambda: now)

    res = updater.update()
    assert res.is_empty


def test_update_appends_existing_year_and_creates_new_year(
    storage: DataStorage,
    updater: DataUpdater,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    k2025 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    k2026 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2026))
    storage.save_file(k2025, bars_to_df([_bar("2025-12-31 22:00")]))

    now = Time.from_str("2026-01-01 02:15")
    monkeypatch.setattr(updater_mod.Time, "now", lambda: now)

    def fake_fetch(
        i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        if Year.from_time(tr.begin) == Year(2025):
            return BarPack(i, tf, tr, (_bar("2025-12-31 23:00"),))
        return BarPack(
            i, tf, tr, (_bar("2026-01-01 00:00"), _bar("2026-01-01 01:00"))
        )

    monkeypatch.setattr(updater_mod.DataProvider, "fetch_bars", fake_fetch)

    res = updater.update(DataKey(Provider.BYBIT))
    assert res.total == 3
    assert len(bars_from_df(storage.load_file(k2025))) == 2
    assert len(bars_from_df(storage.load_file(k2026))) == 2


def test_update_skips_empty_fetch_pack(
    storage: DataStorage,
    updater: DataUpdater,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    k2025 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    storage.save_file(k2025, bars_to_df([_bar("2025-12-31 20:00")]))

    now = Time.from_str("2025-12-31 23:30")
    monkeypatch.setattr(updater_mod.Time, "now", lambda: now)
    monkeypatch.setattr(
        updater_mod.DataProvider,
        "fetch_bars",
        lambda i, tf, tr: BarPack(i, tf, tr, ()),
    )

    res = updater.update()
    assert res.is_empty
    assert len(bars_from_df(storage.load_file(k2025))) == 1


def test_update_not_implemented_branches(
    storage: DataStorage,
    updater: DataUpdater,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    tick_key = DataKey(Provider.BYBIT, iid, MarketData.TICK, Year(2025))
    book_key = DataKey(Provider.BYBIT, iid, MarketData.BOOK, Year(2025))
    dummy_df = bars_to_df([_bar("2025-12-31 20:00")])
    storage.save_file(tick_key, dummy_df)
    storage.save_file(book_key, dummy_df)

    monkeypatch.setattr(
        updater_mod.DataProvider,
        "available_market_data",
        lambda p: {MarketData.TICK, MarketData.BOOK},
    )

    with pytest.raises(
        NotImplementedError, match="Ticks update is not implemented yet"
    ):
        updater.update(DataKey(Provider.BYBIT, iid, MarketData.TICK))

    with pytest.raises(
        NotImplementedError, match="Update Book is not implemented"
    ):
        updater.update(DataKey(Provider.BYBIT, iid, MarketData.BOOK))
