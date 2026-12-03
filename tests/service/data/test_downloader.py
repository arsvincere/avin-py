# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.downloader as downloader_mod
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
from avin.service.data.downloader import DataDownloader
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


def _pack(inst: InstrumentInfo, tf: TimeFrame, tr: TimeRange) -> BarPack:
    bar = Bar(tr.begin, 100.0, 105.0, 95.0, 102.0, 10.0)
    return BarPack(inst, tf, tr, (bar,))


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path)


@pytest.fixture
def downloader(storage: DataStorage) -> DataDownloader:
    inst_service = MagicMock()
    inst_service.get_instrument.return_value = _instrument()
    return DataDownloader(storage, inst_service)


def test_download_returns_empty_when_no_available_range(
    downloader: DataDownloader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    monkeypatch.setattr(
        downloader_mod.DataProvider, "available_range", lambda i, md: None
    )

    res = downloader.download(Provider.BYBIT, iid, MarketData.BAR_1H)
    assert res.is_empty
    assert res.packs == ()


def test_download_bars_all_years_and_skips_empty_pack(
    storage: DataStorage,
    downloader: DataDownloader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    full = TimeRange(
        Time.from_str("2024-06-01 00:00"),
        Time.from_str("2025-03-01 00:00"),
    )
    monkeypatch.setattr(
        downloader_mod.DataProvider, "available_range", lambda i, md: full
    )

    def fake_fetch(
        i: InstrumentInfo, tf: TimeFrame, tr: TimeRange
    ) -> BarPack:
        if Year.from_time(tr.begin) == Year(2024):
            return BarPack(i, tf, tr, ())
        return _pack(i, tf, tr)

    monkeypatch.setattr(downloader_mod.DataProvider, "fetch_bars", fake_fetch)

    res = downloader.download(Provider.BYBIT, iid, MarketData.BAR_1H)

    assert len(res.packs) == 1
    assert res.packs[0].year == Year(2025)
    assert not storage.is_exist(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2024))
    )
    assert storage.is_exist(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    )


def test_download_bars_specific_year_and_out_of_range_year(
    storage: DataStorage,
    downloader: DataDownloader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    full = TimeRange(
        Time.from_str("2024-06-01 00:00"),
        Time.from_str("2025-03-01 00:00"),
    )
    monkeypatch.setattr(
        downloader_mod.DataProvider, "available_range", lambda i, md: full
    )
    monkeypatch.setattr(downloader_mod.DataProvider, "fetch_bars", _pack)

    res_out = downloader.download(
        Provider.BYBIT, iid, MarketData.BAR_1H, Year(2020)
    )
    assert res_out.is_empty

    res_in = downloader.download(
        Provider.BYBIT, iid, MarketData.BAR_1H, Year(2024)
    )
    assert len(res_in.packs) == 1
    assert res_in.packs[0].year == Year(2024)
    assert storage.is_exist(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2024))
    )


def test_download_not_implemented_branches(
    downloader: DataDownloader,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    full = TimeRange(
        Time.from_str("2025-01-01 00:00"),
        Time.from_str("2025-02-01 00:00"),
    )
    monkeypatch.setattr(
        downloader_mod.DataProvider, "available_range", lambda i, md: full
    )

    with pytest.raises(
        NotImplementedError, match="Ticks download is not implemented yet"
    ):
        downloader.download(Provider.BYBIT, iid, MarketData.TICK)

    with pytest.raises(
        NotImplementedError, match="Download for Book is not implemented"
    ):
        downloader.download(Provider.BYBIT, iid, MarketData.BOOK)
