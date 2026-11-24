# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path

import polars as pl

import avin.storage.helper as helper
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.year import Year


@dataclass(frozen=True, slots=True)
class MarketDataKey:
    provider: DataProvider
    iid: InstrumentId | None = None
    market_data: MarketData | None = None
    year: Year | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        if self.iid is not None and not isinstance(self.iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(self.iid).__name__}"
            )

        if self.market_data is not None and not isinstance(
            self.market_data, MarketData
        ):
            raise TypeError(
                f"Expected MarketData, got {type(self.market_data).__name__}"
            )

        if self.year is not None and not isinstance(self.year, Year):
            raise TypeError(f"Expected Year, got {type(self.year).__name__}")

        if self.iid is None and self.market_data is not None:
            raise ValueError("Cannot specify 'market_data' without 'iid'")

        if self.market_data is None and self.year is not None:
            raise ValueError("Cannot specify 'year' without 'market_data'")

    def __str__(self) -> str:
        return str(self.path())

    @property
    def is_file(self) -> bool:
        return (
            self.iid is not None
            and self.market_data is not None
            and self.year is not None
        )

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def path(self) -> Path:
        p = Path(self.provider.key())
        if self.iid is None:
            return p

        p = (
            p
            / self.iid.exchange.key()
            / self.iid.category.key()
            / self.iid.ticker.key()
        )
        if self.market_data is None:
            return p

        p = p / self.market_data.key()
        if self.year is None:
            return p

        return p / f"{self.year.key()}.parquet"


class MarketDataStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: MarketDataKey) -> bool:
        return (self._root / key.path()).exists()

    def available_years(self, key: MarketDataKey) -> list[Year]:
        if key.market_data is None or key.year is not None:
            raise ValueError(
                f"Expected market_data directory key, got '{key}'"
            )

        dir_path = self._root / key.path()
        if not dir_path.is_dir():
            return []

        years = [
            Year.from_key(path.stem) for path in dir_path.glob("*.parquet")
        ]
        years.sort()
        return years

    def last_time(self, key: MarketDataKey) -> Time | None:
        available_years = self.available_years(key)
        if not available_years:
            return None

        last_key = MarketDataKey(
            provider=key.provider,
            iid=key.iid,
            market_data=key.market_data,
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

    def save(self, key: MarketDataKey, df: pl.DataFrame) -> None:
        if not key.is_file:
            raise ValueError(f"Expected file key for save, got '{key}'")

        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected pl.DataFrame, got {type(df).__name__}")

        if df.is_empty():
            raise ValueError(f"Cannot save empty DataFrame for '{key}'")

        path = self._root / key.path()
        helper.atomic_write_parquet(df, path)

    def load(self, key: MarketDataKey) -> pl.DataFrame:
        if not key.is_file:
            raise ValueError(f"Expected file key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"MarketData file not found: {path}")

        return pl.read_parquet(path)

    def delete(self, key: MarketDataKey) -> None:
        target = self._root / key.path()

        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
