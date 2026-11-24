# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import shutil
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import avin.storage.helper as helper
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_info import InstrumentInfo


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
        return self.exchange is None or self.category is None

    def path(self) -> Path:
        p = Path(self.provider.key())
        if self.exchange is None:
            return p

        p = p / self.exchange.key()
        if self.category is None:
            return p

        return p / f"{self.category.key()}.json"


class InstrumentStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: InstrumentKey) -> bool:
        return (self._root / key.path()).exists()

    def save(
        self, key: InstrumentKey, instruments: Iterable[InstrumentInfo]
    ) -> None:
        if not key.is_file:
            raise ValueError(f"Expected file key for save, got '{key}'")

        path = self._root / key.path()
        path.parent.mkdir(parents=True, exist_ok=True)

        payload = [info.to_dict() for info in instruments]
        tmp_path = path.with_suffix(".tmp")
        tmp_path.write_text(
            json.dumps(payload, ensure_ascii=False),
            encoding="utf-8",
        )
        tmp_path.replace(path)

    def load(self, key: InstrumentKey) -> list[InstrumentInfo]:
        if not key.is_file:
            raise ValueError(f"Expected file key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Instruments file not found: {path}")

        raw_list = json.loads(path.read_text(encoding="utf-8"))

        return [InstrumentInfo.from_dict(item) for item in raw_list]

    def delete(self, key: InstrumentKey) -> None:
        target = self._root / key.path()

        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
