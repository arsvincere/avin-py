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

    def available_years(self, key: DataKey) -> list[Year]:
        if key.md is None or key.year is not None:
            raise ValueError(
                f"Expected market data directory key, got '{key}'"
            )

        dir_path = self._root / key.path()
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
            last_key = DataKey(
                provider=key.provider,
                iid=key.iid,
                md=key.md,
                year=available_years[-1],
            )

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

    def save(self, key: DataKey, df: pl.DataFrame) -> None:
        if not key.is_file:
            raise ValueError(f"Expected file key for save, got '{key}'")

        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected pl.DataFrame, got {type(df).__name__}")

        if df.is_empty():
            raise ValueError(f"Cannot save empty DataFrame for '{key}'")

        path = self._root / key.path()
        helper.atomic_write_parquet(df, path)

        log.debug(f"Saved {path}")

    def load(self, key: DataKey) -> pl.DataFrame:
        if not key.is_file:
            raise ValueError(f"Expected file key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"MarketData file not found: {path}")

        return pl.read_parquet(path)

    def delete(self, key: DataKey) -> None:
        target = self._root / key.path()

        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
