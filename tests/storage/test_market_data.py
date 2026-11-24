# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.year import Year
from avin.storage.market_data import MarketDataKey, MarketDataStorage
from avin.storage.schema import Schema

_IID = InstrumentId.parse("MOEX.SHARE.SBER")


def _sample_df(timestamps: list[int]) -> pl.DataFrame:
    rows = [
        {
            "datetime": str(Time(ts)),
            "open": 100.0,
            "high": 105.0,
            "low": 99.0,
            "close": 102.0,
            "volume": 1000.0,
            "timestamp": ts,
        }
        for ts in timestamps
    ]
    return pl.DataFrame(rows, schema=Schema.BAR)


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file"),
    [
        (
            MarketDataKey(DataProvider.TBANK),
            Path("tbank"),
            False,
        ),
        (
            MarketDataKey(DataProvider.TBANK, _IID),
            Path("tbank/moex/share/sber"),
            False,
        ),
        (
            MarketDataKey(DataProvider.TBANK, _IID, MarketData.BAR_1M),
            Path("tbank/moex/share/sber/bar_1m"),
            False,
        ),
        (
            MarketDataKey(
                DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
            ),
            Path("tbank/moex/share/sber/bar_1m/2025.parquet"),
            True,
        ),
    ],
)
def test_market_data_key_path_and_flags(
    key: MarketDataKey, expected_path: Path, is_file: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is (not is_file)


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        (
            {
                "provider": DataProvider.TBANK,
                "market_data": MarketData.BAR_1M,
            },
            "without 'iid'",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "year": Year(2025),
            },
            "without 'market_data'",
        ),
    ],
)
def test_market_data_key_invalid_hierarchy(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(ValueError, match=error_msg):
        MarketDataKey(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        ({"provider": "tbank"}, "Expected DataProvider"),
        (
            {"provider": DataProvider.TBANK, "iid": "MOEX.SHARE.SBER"},
            "Expected InstrumentId",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "market_data": "bar_1m",
            },
            "Expected MarketData",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "market_data": MarketData.BAR_1M,
                "year": 2025,
            },
            "Expected Year",
        ),
    ],
)
def test_market_data_key_invalid_types(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(TypeError, match=error_msg):
        MarketDataKey(**kwargs)  # type: ignore[arg-type]


def test_save_load_and_is_exist(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    key = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )
    t1 = Time.from_str("2025-01-10 10:00:00")
    t2 = Time.from_str("2025-01-10 10:01:00")
    df = _sample_df([t1.ts, t2.ts])

    assert not storage.is_exist(key)

    storage.save(key, df)

    assert storage.is_exist(key)
    assert storage.is_exist(MarketDataKey(DataProvider.TBANK))
    loaded = storage.load(key)
    assert loaded.equals(df)


def test_save_validation_errors(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    dir_key = MarketDataKey(DataProvider.TBANK, _IID, MarketData.BAR_1M)
    file_key = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )

    with pytest.raises(ValueError, match="Expected file key"):
        storage.save(dir_key, _sample_df([1_000_000_000]))

    with pytest.raises(TypeError, match="Expected pl.DataFrame"):
        storage.save(file_key, [{"ts": 1}])  # type: ignore[arg-type]

    empty_df = pl.DataFrame(schema=Schema.BAR)
    with pytest.raises(ValueError, match="empty DataFrame"):
        storage.save(file_key, empty_df)


def test_load_validation_errors(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    dir_key = MarketDataKey(DataProvider.TBANK, _IID)
    file_key = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )

    with pytest.raises(ValueError, match="Expected file key"):
        storage.load(dir_key)

    with pytest.raises(FileNotFoundError, match="MarketData file not found"):
        storage.load(file_key)


def test_available_years_and_last_time(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    dir_key = MarketDataKey(DataProvider.TBANK, _IID, MarketData.BAR_1M)

    assert storage.available_years(dir_key) == []
    assert storage.last_time(dir_key) is None

    k2026 = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2026)
    )
    k2024 = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2024)
    )

    t_2024 = Time.from_str("2024-12-31 18:00:00")
    t_2026_first = Time.from_str("2026-01-05 10:00:00")
    t_2026_last = Time.from_str("2026-03-15 14:30:00")

    storage.save(k2026, _sample_df([t_2026_first.ts, t_2026_last.ts]))
    storage.save(k2024, _sample_df([t_2024.ts]))

    assert storage.available_years(dir_key) == [Year(2024), Year(2026)]
    assert storage.last_time(dir_key) == t_2026_last


def test_available_years_invalid_key(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    iid_key = MarketDataKey(DataProvider.TBANK, _IID)
    file_key = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )

    with pytest.raises(ValueError, match="Expected market_data directory"):
        storage.available_years(iid_key)

    with pytest.raises(ValueError, match="Expected market_data directory"):
        storage.available_years(file_key)


def test_last_time_corrupted_empty_parquet_raises(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    dir_key = MarketDataKey(DataProvider.TBANK, _IID, MarketData.BAR_1M)
    file_key = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )

    path = tmp_path / file_key.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=Schema.BAR).write_parquet(path)

    with pytest.raises(ValueError, match="Empty parquet file"):
        storage.last_time(dir_key)


def test_delete_file_and_dir_prunes_empty_dirs(tmp_path: Path) -> None:
    storage = MarketDataStorage(tmp_path)
    k2024 = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2024)
    )
    k2025 = MarketDataKey(
        DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )
    ts = Time.from_str("2025-01-10 10:00:00").ts

    storage.save(k2024, _sample_df([ts]))
    storage.save(k2025, _sample_df([ts]))

    storage.delete(k2024)
    assert not storage.is_exist(k2024)
    assert storage.is_exist(k2025)

    storage.delete(MarketDataKey(DataProvider.TBANK, _IID))
    assert not storage.is_exist(k2025)
    assert not storage.is_exist(MarketDataKey(DataProvider.TBANK))
    assert list(tmp_path.iterdir()) == []
