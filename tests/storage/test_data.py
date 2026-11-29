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
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.service.data.df import Schema
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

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


def test_save_load_and_is_exist(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))
    t1 = Time.from_str("2025-01-10 10:00:00")
    t2 = Time.from_str("2025-01-10 10:01:00")
    df = _sample_df([t1.ts, t2.ts])

    assert not storage.is_exist(key)

    storage.save_file(key, df)

    assert storage.is_exist(key)
    assert storage.is_exist(DataKey(Provider.TBANK))
    loaded = storage.load_file(key)
    assert loaded.equals(df)


def test_save_validation_errors(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    file_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    with pytest.raises(ValueError, match="Expected file key"):
        storage.save_file(dir_key, _sample_df([1_000_000_000]))

    with pytest.raises(TypeError, match="Expected pl.DataFrame"):
        storage.save_file(file_key, [{"ts": 1}])  # type: ignore[arg-type]

    empty_df = pl.DataFrame(schema=Schema.BAR)
    with pytest.raises(ValueError, match="empty DataFrame"):
        storage.save_file(file_key, empty_df)


def test_load_validation_errors(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _IID)
    file_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    with pytest.raises(ValueError, match="Expected file key"):
        storage.load_file(dir_key)

    with pytest.raises(FileNotFoundError, match="MarketData file not found"):
        storage.load_file(file_key)


def test_available_years_and_last_time(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)

    assert storage.available_years(dir_key) == []
    assert storage.last_time(dir_key) is None

    k2026 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2026))
    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))

    t_2024 = Time.from_str("2024-12-31 18:00:00")
    t_2026_first = Time.from_str("2026-01-05 10:00:00")
    t_2026_last = Time.from_str("2026-03-15 14:30:00")

    storage.save_file(k2026, _sample_df([t_2026_first.ts, t_2026_last.ts]))
    storage.save_file(k2024, _sample_df([t_2024.ts]))

    assert storage.available_years(dir_key) == [Year(2024), Year(2026)]
    assert storage.last_time(dir_key) == t_2026_last


def test_available_years_invalid_key(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    iid_key = DataKey(Provider.TBANK, _IID)
    file_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.available_years(iid_key)

    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.available_years(file_key)


def test_last_time_corrupted_empty_parquet_raises(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    dir_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    file_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    path = tmp_path / file_key.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=Schema.BAR).write_parquet(path)

    with pytest.raises(ValueError, match="Empty parquet file"):
        storage.last_time(dir_key)


def test_delete_file_and_dir_prunes_empty_dirs(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))
    ts = Time.from_str("2025-01-10 10:00:00").ts

    storage.save_file(k2024, _sample_df([ts]))
    storage.save_file(k2025, _sample_df([ts]))

    storage.delete(k2024)
    assert not storage.is_exist(k2024)
    assert storage.is_exist(k2025)

    storage.delete(DataKey(Provider.TBANK, _IID))
    assert not storage.is_exist(k2025)
    assert not storage.is_exist(DataKey(Provider.TBANK))
    assert list(tmp_path.iterdir()) == []


def test_init_invalid_root_type() -> None:
    with pytest.raises(TypeError, match="Expected Path"):
        DataStorage("/tmp/bad")  # type: ignore[arg-type]


def test_keys_and_size(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    assert storage.keys() == []

    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))
    ts = Time.from_str("2025-01-10 10:00:00").ts
    storage.save_file(k2024, _sample_df([ts]))
    storage.save_file(k2025, _sample_df([ts]))

    assert storage.keys() == [k2024, k2025]
    assert storage.keys(DataKey(Provider.TBANK)) == [k2024, k2025]
    assert storage.keys(DataKey(Provider.BYBIT)) == []

    with pytest.raises(ValueError, match="Expected directory key"):
        storage.keys(k2024)

    file_size = storage.size(k2024)
    assert file_size > 0
    assert storage.size(DataKey(Provider.TBANK)) == file_size * 2

    with pytest.raises(FileNotFoundError, match="Market data path not found"):
        storage.size(DataKey(Provider.BYBIT))


def test_last_time_for_file_key(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    assert storage.last_time(k2024) is None

    t_2024 = Time.from_str("2024-12-31 18:00:00")
    t_2025 = Time.from_str("2025-01-10 10:00:00")
    storage.save_file(k2024, _sample_df([t_2024.ts]))
    storage.save_file(k2025, _sample_df([t_2025.ts]))

    assert storage.last_time(k2024) == t_2024
    assert storage.last_time(k2025) == t_2025


def test_load_range_multi_year_and_empty_slice(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    t1 = Time.from_str("2024-12-31 23:58:00")
    t2 = Time.from_str("2024-12-31 23:59:00")
    t3 = Time.from_str("2025-01-01 00:00:00")
    t4 = Time.from_str("2025-01-01 00:01:00")

    storage.save_file(k2024, _sample_df([t1.ts, t2.ts]))
    storage.save_file(k2025, _sample_df([t3.ts, t4.ts]))

    tr = TimeRange(t2, t4)
    df = storage.load_range(md_key, tr)
    assert df is not None
    assert df["timestamp"].to_list() == [t2.ts, t3.ts]

    empty_tr = TimeRange(
        Time.from_str("2025-06-01 00:00:00"),
        Time.from_str("2025-06-02 00:00:00"),
    )
    assert storage.load_range(md_key, empty_tr) is None


def test_load_range_errors(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))
    tr = TimeRange(
        Time.from_str("2025-01-01 00:00:00"),
        Time.from_str("2025-01-02 00:00:00"),
    )

    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.load_range(k2025, tr)

    with pytest.raises(TypeError, match="Expected TimeRange"):
        storage.load_range(md_key, "2025-01-01")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="empty TimeRange"):
        storage.load_range(md_key, TimeRange(tr.begin, tr.begin))

    with pytest.raises(FileNotFoundError, match="MarketData dir not found"):
        storage.load_range(md_key, tr)

    storage.save_file(
        k2025, _sample_df([Time.from_str("2025-01-01 10:00:00").ts])
    )
    tr_2024 = TimeRange(
        Time.from_str("2024-01-01 00:00:00"),
        Time.from_str("2024-01-02 00:00:00"),
    )
    with pytest.raises(FileNotFoundError, match="No MarketData files"):
        storage.load_range(md_key, tr_2024)


def test_load_last_multi_year_and_errors(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    k2024 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2024))
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    with pytest.raises(ValueError, match="Expected market data directory"):
        storage.load_last(k2025, 1)

    with pytest.raises(TypeError, match="Expected int"):
        storage.load_last(md_key, True)

    with pytest.raises(ValueError, match="must be >= 1"):
        storage.load_last(md_key, 0)

    with pytest.raises(FileNotFoundError, match="No MarketData files"):
        storage.load_last(md_key, 5)

    t1 = Time.from_str("2024-12-31 23:58:00")
    t2 = Time.from_str("2024-12-31 23:59:00")
    t3 = Time.from_str("2025-01-01 00:00:00")
    storage.save_file(k2024, _sample_df([t1.ts, t2.ts]))
    storage.save_file(k2025, _sample_df([t3.ts]))

    df = storage.load_last(md_key, 2)
    assert df is not None
    assert df["timestamp"].to_list() == [t2.ts, t3.ts]


def test_load_last_empty_parquet_returns_none(tmp_path: Path) -> None:
    storage = DataStorage(tmp_path)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    k2025 = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    path = tmp_path / k2025.path()
    path.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(schema=Schema.BAR).write_parquet(path)

    assert storage.load_last(md_key, 5) is None
