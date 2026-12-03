# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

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
from avin.service.data.result import (
    DataConvertResult,
    DataDeleteResult,
    DataDownloadResult,
    DataInfoResult,
    DataPruneResult,
    DataUpdateResult,
)
from avin.storage.data_key import DataKey


def _instrument(ticker: str = "BTCUSDT") -> InstrumentInfo:
    return InstrumentInfo(
        provider=Provider.BYBIT,
        iid=InstrumentId.parse(f"BYBIT.PERPETUAL.{ticker}"),
        name=ticker,
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={},
    )


def _pack(inst: InstrumentInfo, year: int = 2025) -> BarPack:
    tr = TimeRange(
        Time.from_str(f"{year}-01-01 00:00"),
        Time.from_str(f"{year}-01-01 02:00"),
    )
    bars = (
        Bar(
            Time.from_str(f"{year}-01-01 00:00"),
            100.0,
            105.0,
            95.0,
            102.0,
            10.0,
        ),
        Bar(
            Time.from_str(f"{year}-01-01 01:00"),
            102.0,
            108.0,
            100.0,
            106.0,
            12.0,
        ),
    )
    return BarPack(inst, TimeFrame.H1, tr, bars)


# DataInfoResult -------------------------------------------------------------


def test_data_info_result_empty_and_filled() -> None:
    empty = DataInfoResult(())
    assert empty.is_empty
    assert empty.total_files == 0
    assert empty.total_size == 0
    assert empty.report() == "No market data found."

    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    k1 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2024))
    k2 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    res = DataInfoResult(((k1, 1024), (k2, 2048)))

    assert not res.is_empty
    assert res.total_files == 2
    assert res.total_size == 3072
    report = res.report()
    assert "BYBIT.PERPETUAL.BTCUSDT" in report
    assert "2024-2025" in report
    assert "2 files" in report


def test_data_info_result_validation() -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    dir_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H)
    file_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))

    with pytest.raises(ValueError, match="Expected file DataKey"):
        DataInfoResult(((dir_key, 10),))
    with pytest.raises(ValueError, match="'size' must be >= 0"):
        DataInfoResult(((file_key, -1),))


# DataDownloadResult ---------------------------------------------------------


def test_data_download_result_empty_and_filled() -> None:
    inst = _instrument()
    empty = DataDownloadResult(inst, MarketData.BAR_1H, ())
    assert empty.is_empty
    assert empty.total == 0
    assert "No Bar 1H data found" in empty.report()

    p2024 = _pack(inst, 2024)
    p2025 = _pack(inst, 2025)
    res = DataDownloadResult(inst, MarketData.BAR_1H, (p2024, p2025))
    assert not res.is_empty
    assert res.total == 4
    report = res.report()
    assert "2024" in report
    assert "2025" in report
    assert "Total downloaded:" in report


def test_data_download_result_validation() -> None:
    inst = _instrument()
    other_inst = _instrument("ETHUSDT")
    pack = _pack(other_inst)

    with pytest.raises(ValueError, match="Pack instrument mismatch"):
        DataDownloadResult(inst, MarketData.BAR_1H, (pack,))


# DataConvertResult ----------------------------------------------------------


def test_data_convert_result_empty_and_filled() -> None:
    inst = _instrument()
    empty = DataConvertResult(inst, MarketData.BAR_1M, MarketData.BAR_5M, ())
    assert empty.is_empty
    assert empty.total == 0
    assert "No Bar 1M data found to convert" in empty.report()

    res = DataConvertResult(
        inst,
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        ((Year(2024), 100), (Year(2025), 50)),
    )
    assert not res.is_empty
    assert res.total == 150
    report = res.report()
    assert "Bar 1M" in report
    assert "Bar 5M" in report
    assert "Total converted:" in report


def test_data_convert_result_validation() -> None:
    inst = _instrument()

    with pytest.raises(ValueError, match="'count' must be > 0"):
        DataConvertResult(
            inst, MarketData.BAR_1M, MarketData.BAR_5M, ((Year(2025), 0),)
        )


# DataUpdateResult -----------------------------------------------------------


def test_data_update_result_empty_and_filled() -> None:
    empty = DataUpdateResult(())
    assert empty.is_empty
    assert empty.instruments_count == 0
    assert empty.total == 0
    assert empty.report() == "All market data is up to date."

    p1 = _pack(_instrument("BTCUSDT"), 2025)
    p2 = _pack(_instrument("ETHUSDT"), 2025)
    res = DataUpdateResult((p1, p2))
    assert not res.is_empty
    assert res.instruments_count == 2
    assert res.total == 4
    report = res.report()
    assert "2 instruments (4 bars)" in report


# DataPruneResult ------------------------------------------------------------


def test_data_prune_result_empty_and_filled() -> None:
    empty = DataPruneResult(())
    assert empty.is_empty
    assert empty.total_files == 0
    assert empty.total_size == 0
    assert empty.report() == "Nothing to prune."

    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    k1 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2024))
    res = DataPruneResult(((k1, 512),))
    assert not res.is_empty
    assert res.total_files == 1
    assert res.total_size == 512
    report = res.report()
    assert "Total removed:" in report
    assert "1 files" in report


def test_data_prune_result_validation() -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    dir_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H)
    file_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))

    with pytest.raises(ValueError, match="Expected file DataKey"):
        DataPruneResult(((dir_key, 10),))
    with pytest.raises(ValueError, match="'size' must be >= 0"):
        DataPruneResult(((file_key, -5),))


# DataDeleteResult -----------------------------------------------------------


def test_data_delete_result() -> None:
    key = DataKey(Provider.BYBIT)
    res_yes = DataDeleteResult(key, True)
    assert res_yes.report() == "Deleted market data: bybit"

    res_no = DataDeleteResult(key, False)
    assert res_no.report() == "No market data found: bybit"
