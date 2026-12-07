# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterator

from avin.domain.instrument.instrument_id import InstrumentId


class Watchlist:
    def __init__(
        self,
        name: str,
        iids: list[InstrumentId],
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

    def __str__(self) -> str:
        return self._name

    def __len__(self) -> int:
        return len(self._iids)

    def __iter__(self) -> Iterator[InstrumentId]:
        return iter(self._iids)

    def __getitem__(self, index) -> InstrumentId:
        return self._iids[index]

    def __contains__(self, item: object) -> bool:
        return item in self._iids

    @property
    def name(self) -> str:
        return self._name

    @property
    def iids(self) -> list[InstrumentId]:
        return self._iids

    @property
    def is_empty(self) -> bool:
        return not self._iids

    def add(self, iid: InstrumentId) -> None:
        self._iids.append(iid)

    def remove(self, iid: InstrumentId) -> None:
        self._iids.remove(iid)

    def clear(self) -> None:
        self._iids.clear()
