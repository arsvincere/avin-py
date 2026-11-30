# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from collections.abc import Callable

from avin.domain.chart.chart import BarCallback, Chart


class BaseIndicator(ABC):
    @abstractmethod
    def __init__(self, name: str) -> None:
        self._id = str(uuid.uuid4())
        self._name = name
        self._unsubscribers: list[Callable[[], None]] = []

    def __str__(self) -> str:
        return self._name

    @property
    def id(self) -> str:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    def watch(
        self,
        chart: Chart,
        on_new: BarCallback | None = None,
        on_upd: BarCallback | None = None,
    ) -> None:
        unsub = chart.subscribe(on_new=on_new, on_upd=on_upd)
        self._unsubscribers.append(unsub)

    def detach(self) -> None:
        for unsub in self._unsubscribers:
            unsub()
        self._unsubscribers.clear()
