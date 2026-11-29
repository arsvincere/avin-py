# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import shutil
from pathlib import Path

import polars as pl

import avin.storage.helper as helper
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataStorage:
    def __init__(self, root: Path) -> None:
        if not isinstance(root, Path):
            raise TypeError(f"Expected Path, got {type(root).__name__}")

        self._root = root

    def is_exist(self, key: DataKey) -> bool:
        return (self._root / key.path()).exists()

    def keys(self, prefix: DataKey | None = None) -> list[DataKey]:
        if prefix is not None and not prefix.is_dir:
            raise ValueError(
                f"Expected directory key for keys, got '{prefix}'"
            )

        base = self._root if prefix is None else self._root / prefix.path()
        if not base.exists():
            return []

        result: list[DataKey] = []
        for path in sorted(base.rglob("*.parquet")):
            rel = path.relative_to(self._root)
            result.append(DataKey.from_path(rel))

        return result

    def size(self, key: DataKey) -> int:
        target = self._root / key.path()
        if not target.exists():
            raise FileNotFoundError(f"Market data path not found: {target}")

        if key.is_file:
            return target.stat().st_size

        return sum(p.stat().st_size for p in target.rglob("*") if p.is_file())

    def available_years(self, md_key: DataKey) -> list[Year]:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        dir_path = self._root / md_key.path()
        if not dir_path.is_dir():
            return []

        years = [
            Year.from_key(path.stem) for path in dir_path.glob("*.parquet")
        ]
        years.sort()
        return years

    def last_time(self, key: DataKey) -> Time | None:
        if key.is_file:
            last_key = key
            if not self.is_exist(last_key):
                return None
        else:
            available_years = self.available_years(key)
            if not available_years:
                return None
            last_key = key + available_years[-1]

        path = self._root / last_key.path()
        last_ts = (
            pl.scan_parquet(path)
            .select(pl.col("timestamp").max())
            .collect()
            .item()
        )
        if last_ts is None:
            raise ValueError(f"Empty parquet file in storage: {path}")

        return Time(int(last_ts))

    def save_file(self, file_key: DataKey, df: pl.DataFrame) -> None:
        if not file_key.is_file:
            raise ValueError(f"Expected file key for save, got '{file_key}'")

        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected pl.DataFrame, got {type(df).__name__}")

        if df.is_empty():
            raise ValueError(f"Cannot save empty DataFrame for '{file_key}'")

        path = self._root / file_key.path()
        helper.atomic_write_parquet(df, path)

        log.debug(f"Saved {path}")

    def delete(self, key: DataKey) -> None:
        target = self._root / key.path()

        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)

    def load_file(self, file_key: DataKey) -> pl.DataFrame:
        if not file_key.is_file:
            raise ValueError(f"Expected file key for load, got '{file_key}'")

        path = self._root / file_key.path()
        if not path.is_file():
            raise FileNotFoundError(f"MarketData file not found: {path}")

        return pl.read_parquet(path)

    def load_range(
        self, md_key: DataKey, time_range: TimeRange
    ) -> pl.DataFrame | None:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        if not isinstance(time_range, TimeRange):
            raise TypeError(
                f"Expected TimeRange, got {type(time_range).__name__}"
            )

        if time_range.is_empty():
            raise ValueError("Cannot load empty TimeRange")

        dir_path = self._root / md_key.path()
        if not dir_path.is_dir():
            raise FileNotFoundError(f"MarketData dir not found: {dir_path}")

        paths: list[Path] = []
        for year in time_range.to_years():
            year_key = md_key + year
            file_path = self._root / year_key.path()
            if file_path.is_file():
                paths.append(file_path)

        if not paths:
            raise FileNotFoundError(
                f"No MarketData files found for '{md_key}' in {time_range}"
            )

        scans = [
            pl.scan_parquet(path).filter(
                (pl.col("timestamp") >= time_range.begin.ts)
                & (pl.col("timestamp") < time_range.end.ts)
            )
            for path in paths
        ]
        df = pl.concat(scans).collect()

        if df.is_empty():
            return None

        return df

    def load_last(self, md_key: DataKey, count: int) -> pl.DataFrame | None:
        if not md_key.is_md:
            raise ValueError(
                f"Expected market data directory key, got '{md_key}'"
            )

        if not isinstance(count, int) or isinstance(count, bool):
            raise TypeError(
                f"Expected int for 'count', got {type(count).__name__}"
            )

        if count < 1:
            raise ValueError(f"'count' must be >= 1, got {count}")

        years = self.available_years(md_key)
        if not years:
            raise FileNotFoundError(
                f"No MarketData files found for '{md_key}'"
            )

        chunks: list[pl.DataFrame] = []
        remaining = count

        for year in reversed(years):
            file_key = md_key + year
            file_path = self._root / file_key.path()
            chunk = pl.scan_parquet(file_path).tail(remaining).collect()
            if chunk.is_empty():
                continue

            chunks.append(chunk)
            remaining -= len(chunk)
            if remaining <= 0:
                break

        if not chunks:
            return None

        chunks.reverse()

        return pl.concat(chunks)
