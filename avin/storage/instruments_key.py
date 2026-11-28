# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange


@dataclass(frozen=True, slots=True)
class InstrumentsKey:
    provider: Provider
    exchange: Exchange | None = None
    category: Category | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(self.provider).__name__}"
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
        return self.category is not None

    @property
    def is_dir(self) -> bool:
        return not self.is_file

    def as_provider_exchange(self) -> tuple[Provider, Exchange]:
        if self.exchange is None:
            raise ValueError(
                f"Expected exchange InstrumentsKey, got '{self}'"
            )

        return self.provider, self.exchange

    def as_provider_exchange_category(
        self,
    ) -> tuple[Provider, Exchange, Category]:
        if self.exchange is None or self.category is None:
            raise ValueError(
                f"Expected category InstrumentsKey, got '{self}'"
            )

        return self.provider, self.exchange, self.category

    def path(self) -> Path:
        p = Path(self.provider.key())
        if self.exchange is not None:
            p = p / self.exchange.key()

        if self.category is not None:
            p = p / f"{self.category.key()}.json"

        return p

    @classmethod
    def from_path(cls, path: Path) -> InstrumentsKey:
        if not isinstance(path, Path):
            raise TypeError(f"Expected Path, got {type(path).__name__}")

        if path.is_absolute():
            raise ValueError(f"Expected relative path, got '{path}'")

        if len(path.parts) != 3 or path.suffix != ".json":
            raise ValueError(
                f"Invalid instrument key path '{path}'. "
                "Expected '<provider>/<exchange>/<category>.json'"
            )

        p_key, e_key, c_file = path.parts
        return cls(
            provider=Provider.from_key(p_key),
            exchange=Exchange.from_key(e_key),
            category=Category.from_key(c_file.removesuffix(".json")),
        )
