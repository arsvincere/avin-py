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
from pathlib import Path

import avin.storage.helper as helper
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.storage.instrument_key import InstrumentKey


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

        payload = [info.to_dict() for info in instruments]
        if not payload:
            raise ValueError(
                f"Cannot save empty instruments list for '{key}'"
            )

        path = self._root / key.path()

        helper.atomic_write_json(payload, path)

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
