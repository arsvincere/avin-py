# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from pathlib import Path

import msgspec

import avin.storage.helper as helper
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist

log = logging.getLogger(__name__)


class WatchlistStorage:
    def __init__(self, root: Path) -> None:
        self._root = root

    def names(self) -> list[str]:
        if not self._root.is_dir():
            return []

        return sorted(path.stem for path in self._root.glob("*.json"))

    def is_exist(self, name: str) -> bool:
        return self._path(name).is_file()

    def save(self, wl: Watchlist) -> None:
        path = self._path(wl.name)
        items = [str(iid) for iid in wl.iids]
        raw = msgspec.json.format(msgspec.json.encode(items), indent=4)
        helper.atomic_write_bytes(raw, path)

        log.debug(f"Saved {path}")

    def load(self, name: str) -> Watchlist:
        path = self._path(name)
        if not path.is_file():
            raise FileNotFoundError(f"Watchlist file not found: {path}")

        raw = msgspec.json.decode(path.read_bytes(), type=list[str])
        assets = [InstrumentId.parse(item) for item in raw]

        return Watchlist(name=path.stem, iids=assets)

    def delete(self, name: str) -> None:
        path = self._path(name)
        if not path.is_file():
            return

        path.unlink()
        helper.prune_empty_dirs(path.parent, self._root)

    def _path(self, name: str) -> Path:
        normalized = name.strip()
        if not normalized:
            raise ValueError("Watchlist name cannot be empty")

        if "/" in normalized or "\\" in normalized:
            raise ValueError(
                f"Invalid watchlist name '{name}': "
                "cannot contain path separators"
            )

        return self._root / f"{normalized}.json"
