# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.year import Year


@dataclass(frozen=True, slots=True)
class DataKey:
    provider: Provider
    iid: InstrumentId | None = None
    md: MarketData | None = None
    year: Year | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(self.provider).__name__}"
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

        if self.md is not None and self.iid is None:
            raise ValueError("Cannot specify 'md' without 'iid'")

        if self.year is not None and self.md is None:
            raise ValueError("Cannot specify 'year' without 'md'")

    def __str__(self) -> str:
        return str(self.path())

    def __add__(self, other: object) -> DataKey:
        if isinstance(other, InstrumentId):
            if not self.is_provider:
                raise ValueError(
                    f"Cannot add InstrumentId to DataKey '{self}'"
                )
            return DataKey(self.provider, other)

        if isinstance(other, MarketData):
            if not self.is_instrument:
                raise ValueError(f"Cannot add MarketData to DataKey '{self}'")
            return DataKey(self.provider, self.iid, other)

        if isinstance(other, Year):
            if not self.is_md:
                raise ValueError(f"Cannot add Year to DataKey '{self}'")
            return DataKey(self.provider, self.iid, self.md, other)

        return NotImplemented

    @property
    def is_provider(self) -> bool:
        return self.iid is None

    @property
    def is_instrument(self) -> bool:
        return self.iid is not None and self.md is None

    @property
    def is_md(self) -> bool:
        return self.md is not None and self.year is None

    @property
    def is_year(self) -> bool:
        return self.year is not None

    @property
    def is_file(self) -> bool:
        return self.year is not None

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def as_provider_iid(self) -> tuple[Provider, InstrumentId]:
        if self.iid is None:
            raise ValueError(f"Expected instrument DataKey, got '{self}'")

        return self.provider, self.iid

    def as_provider_iid_md(self) -> tuple[Provider, InstrumentId, MarketData]:
        if self.iid is None or self.md is None:
            raise ValueError(f"Expected market data DataKey, got '{self}'")

        return self.provider, self.iid, self.md

    def as_provider_iid_md_year(
        self,
    ) -> tuple[Provider, InstrumentId, MarketData, Year]:
        if self.iid is None or self.md is None or self.year is None:
            raise ValueError(f"Expected file DataKey, got '{self}'")

        return self.provider, self.iid, self.md, self.year

    def path(self) -> Path:
        p = Path(self.provider.key())

        if self.iid is not None:
            p = (
                p
                / self.iid.exchange.key()
                / self.iid.category.key()
                / self.iid.ticker.key()
            )

        if self.md is not None:
            p = p / self.md.key()

        if self.year is not None:
            p = p / f"{self.year.key()}.parquet"

        return p

    @classmethod
    def from_path(cls, path: Path) -> DataKey:
        if not isinstance(path, Path):
            raise TypeError(f"Expected Path, got {type(path).__name__}")

        if path.is_absolute():
            raise ValueError(f"Expected relative path, got '{path}'")

        if len(path.parts) != 6 or path.suffix != ".parquet":
            raise ValueError(
                f"Invalid market data key path '{path}'. "
                "Expected '<provider>/<exchange>/<category>/"
                "<ticker>/<md>/<year>.parquet'"
            )

        p_key, e_key, c_key, t_key, md_key, y_file = path.parts
        iid = InstrumentId(
            exchange=Exchange.from_key(e_key),
            category=Category.from_key(c_key),
            ticker=Ticker(t_key),
        )
        return cls(
            provider=Provider.from_key(p_key),
            iid=iid,
            md=MarketData.from_key(md_key),
            year=Year.from_key(y_file.removesuffix(".parquet")),
        )
