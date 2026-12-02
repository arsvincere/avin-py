# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterator
from typing import Protocol

from avin.domain.instrument.instrument_id import InstrumentId


class WatchlistService(Protocol):
    def save(self, wl: Watchlist) -> None: ...

    def delete(self, name: str) -> None: ...


class Watchlist:
    def __init__(
        self,
        name: str,
        iids: list[InstrumentId],
        service: WatchlistService | None = None,
    ) -> None:
        normalized = name.strip()
        if not normalized:
            raise ValueError("Watchlist name cannot be empty")

        if "/" in normalized or "\\" in normalized:
            raise ValueError(
                f"Invalid watchlist name '{name}': "
                "cannot contain path separators"
            )

        self._name = normalized
        self._iids = iids
        self._service = service

    def __str__(self) -> str:
        return self._name

    def __len__(self) -> int:
        return len(self._iids)

    def __iter__(self) -> Iterator[InstrumentId]:
        return iter(self._iids)

    def __contains__(self, item: object) -> bool:
        return item in self._iids

    @property
    def name(self) -> str:
        return self._name

    @property
    def iids(self) -> list[InstrumentId]:
        return self._iids

    def add(self, iid: InstrumentId) -> None:
        self._iids.append(iid)

    def remove(self, iid: InstrumentId) -> None:
        self._iids.remove(iid)

    def clear(self) -> None:
        self._iids.clear()

    def save(self) -> None:
        if self._service is None:
            raise RuntimeError(
                f"Service is not attached to watchlist '{self._name}'"
            )

        self._service.save(self)

    def delete(self) -> None:
        if self._service is None:
            raise RuntimeError(
                f"Service is not attached to watchlist '{self._name}'"
            )

        self._service.delete(self._name)
