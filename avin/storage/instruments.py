# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import json
import logging
import shutil
from collections.abc import Iterable
from pathlib import Path

import avin.storage.helper as helper
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.storage.instruments_key import InstrumentsKey

log = logging.getLogger(__name__)


class InstrumentsStorage:
    def __init__(self, root: Path) -> None:
        if not isinstance(root, Path):
            raise TypeError(f"Expected Path, got {type(root).__name__}")

        self._root = root

    def is_exist(self, key: InstrumentsKey) -> bool:
        return (self._root / key.path()).exists()

    def keys(
        self, prefix: InstrumentsKey | None = None
    ) -> list[InstrumentsKey]:
        if prefix is not None and not prefix.is_dir:
            raise ValueError(
                f"Expected directory key for keys, got '{prefix}'"
            )

        base = self._root if prefix is None else self._root / prefix.path()
        if not base.exists():
            return []

        result: list[InstrumentsKey] = []
        for path in sorted(base.rglob("*.json")):
            rel = path.relative_to(self._root)
            result.append(InstrumentsKey.from_path(rel))

        return result

    def size(self, key: InstrumentsKey) -> int:
        target = self._root / key.path()
        if not target.exists():
            raise FileNotFoundError(f"Instruments path not found: {target}")

        if key.is_file:
            return target.stat().st_size

        return sum(p.stat().st_size for p in target.rglob("*") if p.is_file())

    def save(
        self, key: InstrumentsKey, instruments: Iterable[InstrumentInfo]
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

        log.debug(f"Saved {path}")

    def load(self, key: InstrumentsKey) -> list[InstrumentInfo]:
        if not key.is_file:
            raise ValueError(f"Expected file key for load, got '{key}'")

        path = self._root / key.path()
        if not path.is_file():
            raise FileNotFoundError(f"Instruments file not found: {path}")

        raw_list = json.loads(path.read_text(encoding="utf-8"))

        return [InstrumentInfo.from_dict(item) for item in raw_list]

    def delete(self, key: InstrumentsKey) -> None:
        target = self._root / key.path()

        if not target.exists():
            return

        if key.is_file:
            target.unlink()
        else:
            shutil.rmtree(target)

        helper.prune_empty_dirs(target.parent, self._root)
