# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.year import Year


@dataclass(frozen=True, slots=True)
class MarketDataKey:
    provider: DataProvider
    iid: InstrumentId | None = None
    md: MarketData | None = None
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

        if self.md is not None and not isinstance(self.md, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(self.md).__name__}"
            )

        if self.year is not None and not isinstance(self.year, Year):
            raise TypeError(f"Expected Year, got {type(self.year).__name__}")

        if self.iid is None and self.md is not None:
            raise ValueError("Cannot specify 'md' without 'iid'")

        if self.md is None and self.year is not None:
            raise ValueError("Cannot specify 'year' without 'md'")

    def __str__(self) -> str:
        return str(self.path())

    @property
    def is_file(self) -> bool:
        return (
            self.iid is not None
            and self.md is not None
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
        if self.md is None:
            return p

        p = p / self.md.key()
        if self.year is None:
            return p

        return p / f"{self.year.key()}.parquet"
