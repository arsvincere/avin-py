# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.converter as converter_mod
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year
from avin.service.data.converter import DataConverter
from avin.service.data.df import bars_from_df, bars_to_df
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


def _sample_bars(ts_list: list[str]) -> list[Bar]:
    return [
        Bar(Time.from_str(ts), 100.0, 105.0, 95.0, 102.0, 10.0)
        for ts in ts_list
    ]


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path)


@pytest.fixture
def converter(storage: DataStorage) -> DataConverter:
    inst_service = MagicMock()
    inst_service.get_instrument.return_value = _instrument()
    return DataConverter(storage, inst_service)


def test_convert_invalid_pair_raises_value_error(
    converter: DataConverter,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

    with pytest.raises(ValueError, match="Cannot convert"):
        converter.convert(
            Provider.BYBIT, iid, MarketData.BAR_4H, MarketData.BAR_1H
        )


def test_convert_returns_empty_when_no_source_data(
    converter: DataConverter,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

    res_all = converter.convert(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M
    )
    assert res_all.is_empty
    assert res_all.items == ()

    res_year = converter.convert(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)
    )
    assert res_year.is_empty
    assert res_year.items == ()


def test_convert_bars_single_and_multiple_years(
    storage: DataStorage,
    converter: DataConverter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    b_2024 = _sample_bars(
        ["2024-05-01 10:00", "2024-05-01 10:01", "2024-05-01 10:02"]
    )
    b_2025 = _sample_bars(["2025-05-01 10:00", "2025-05-01 10:01"])

    storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1M, Year(2024)),
        bars_to_df(b_2024),
    )
    storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BAR_1M, Year(2025)),
        bars_to_df(b_2025),
    )

    def fake_convert_bars(
        bars: list[Bar], in_tf: TimeFrame, out_tf: TimeFrame
    ) -> list[Bar]:
        assert in_tf is TimeFrame.M1
        assert out_tf is TimeFrame.M5
        return [bars[0]]

    monkeypatch.setattr(converter_mod, "_convert_bars", fake_convert_bars)

    res_one = converter.convert(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, Year(2024)
    )
    assert res_one.items == ((Year(2024), 1),)
    dst_2024 = DataKey(Provider.BYBIT, iid, MarketData.BAR_5M, Year(2024))
    assert storage.is_exist(dst_2024)
    assert len(bars_from_df(storage.load_file(dst_2024))) == 1

    res_all = converter.convert(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M
    )
    assert res_all.items == ((Year(2024), 1), (Year(2025), 1))
    dst_2025 = DataKey(Provider.BYBIT, iid, MarketData.BAR_5M, Year(2025))
    assert storage.is_exist(dst_2025)


def test_convert_not_implemented_branches(
    storage: DataStorage,
    converter: DataConverter,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

    with pytest.raises(NotImplementedError):
        converter_mod._convert_bars([], TimeFrame.M1, TimeFrame.M5)

    with pytest.raises(NotImplementedError):
        converter_mod._convert_ticks([], MarketData.BAR_1M)

    dummy_df = bars_to_df(_sample_bars(["2025-05-01 10:00"]))
    storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.TICK, Year(2025)), dummy_df
    )
    storage.save_file(
        DataKey(Provider.BYBIT, iid, MarketData.BOOK, Year(2025)), dummy_df
    )

    monkeypatch.setattr(MarketData, "can_convert", lambda s, t: True)
    with pytest.raises(
        NotImplementedError, match="Ticks conversion is not implemented yet"
    ):
        converter.convert(
            Provider.BYBIT,
            iid,
            MarketData.TICK,
            MarketData.BAR_1M,
            Year(2025),
        )

    with pytest.raises(NotImplementedError, match="is not implemented"):
        converter.convert(
            Provider.BYBIT,
            iid,
            MarketData.BOOK,
            MarketData.BAR_1M,
            Year(2025),
        )
