# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import msgspec
import polars as pl

import avin.storage.helper as helper
from avin.domain.data.data_kind import DataKind
from avin.storage.analytics_key import AnalyticsKey
from avin.storage.helper import atomic_write_bytes

log = logging.getLogger(__name__)

type DataType = pl.DataFrame | dict[str, Any] | list[Any] | str | bytes


class AnalyticsStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def is_exist(self, key: AnalyticsKey) -> bool:
        return (self._root / key.path()).is_file()

    def save(self, key: AnalyticsKey, data: DataType) -> None:
        path = self._root / key.path()

        match key.kind:
            case DataKind.DF:
                assert isinstance(data, pl.DataFrame)
                if data.is_empty():
                    raise ValueError(
                        f"Cannot save empty DataFrame for '{key}'"
                    )
                helper.atomic_write_parquet(data, path)

            case DataKind.JSON:
                assert isinstance(data, dict | list)
                raw = msgspec.json.format(msgspec.json.encode(data), indent=2)
                atomic_write_bytes(raw, path)

            case DataKind.TEXT:
                assert isinstance(data, str)
                atomic_write_bytes(data.encode("utf-8"), path)

            case DataKind.BIN:
                assert isinstance(data, bytes)
                atomic_write_bytes(data, path)

        log.debug(f"Saved {path}")

    def load(
        self, key: AnalyticsKey, columns: Sequence[str] | None = None
    ) -> DataType:
        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Analytics file not found: {path}")

        match key.kind:
            case DataKind.DF:
                cols = list(columns) if columns is not None else None
                return pl.read_parquet(path, columns=cols)

            case DataKind.JSON:
                return msgspec.json.decode(path.read_bytes())

            case DataKind.TEXT:
                return path.read_text(encoding="utf-8")

            case DataKind.BIN:
                return path.read_bytes()

            case _:
                raise ValueError(f"Unknown data kind: {key.kind}")

    def delete(self, key: AnalyticsKey) -> None:
        path = self._root / key.path()
        if not path.is_file():
            return

        path.unlink()

        helper.prune_empty_dirs(path.parent, self._root)
