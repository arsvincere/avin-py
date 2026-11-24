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
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange


@dataclass(frozen=True, slots=True)
class InstrumentKey:
    provider: DataProvider
    exchange: Exchange | None = None
    category: Category | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        if self.exchange is not None and not isinstance(
            self.exchange, Exchange
        ):
            raise TypeError(
                f"Expected Exchange, got {type(self.exchange).__name__}"
            )

        if self.category is not None and not isinstance(
            self.category, Category
        ):
            raise TypeError(
                f"Expected Category, got {type(self.category).__name__}"
            )

        if self.exchange is None and self.category is not None:
            raise ValueError("Cannot specify 'category' without 'exchange'")

    def __str__(self) -> str:
        return str(self.path())

    @property
    def is_file(self) -> bool:
        return self.exchange is not None and self.category is not None

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def path(self) -> Path:
        p = Path(self.provider.key())
        if self.exchange is None:
            return p

        p = p / self.exchange.key()
        if self.category is None:
            return p

        return p / f"{self.category.key()}.json"
