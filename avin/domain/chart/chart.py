# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Iterator
from typing import overload

from avin.domain.chart.bar import Bar
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.time import Time
from avin.domain.timeframe import TimeFrame


class Chart:
    def __init__(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars: Iterable[Bar] | None = None,
    ) -> None:
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )

        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        self._iid = iid
        self._tf = tf
        self._bars: list[Bar] = []

        if bars is not None:
            for bar in bars:
                if not isinstance(bar, Bar):
                    raise TypeError(f"Expected Bar, got {type(bar).__name__}")
                if self._bars and bar.t <= self._bars[-1].t:
                    raise ValueError(
                        f"Bars must be strictly sorted by time: "
                        f"{self._bars[-1].t} >= {bar.t}"
                    )
                self._bars.append(bar)

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self) -> Iterator[Bar]:
        return iter(self._bars)

    @overload
    def __getitem__(self, index: int) -> Bar: ...

    @overload
    def __getitem__(self, index: slice) -> list[Bar]: ...

    def __getitem__(self, index: int | slice) -> Bar | list[Bar]:
        if not isinstance(index, int | slice):
            raise TypeError(
                f"Chart index must be int or slice, "
                f"got {type(index).__name__}"
            )

        return self._bars[index]

    def __str__(self) -> str:
        return f"Chart {self.ticker} {self.tf}"

    @property
    def iid(self) -> InstrumentId:
        return self._iid

    @property
    def ticker(self) -> Ticker:
        return self._iid.ticker

    @property
    def tf(self) -> TimeFrame:
        return self._tf

    @property
    def bars(self) -> list[Bar]:
        return self._bars

    @property
    def first(self) -> Bar | None:
        if not self._bars:
            return None

        return self._bars[0]

    @property
    def last(self) -> Bar | None:
        if not self._bars:
            return None

        return self._bars[-1]

    @property
    def last_price(self) -> float | None:
        bar = self.last
        if bar is None:
            return None

        return bar.c

    @property
    def is_empty(self) -> bool:
        return not self._bars

    def select(self, from_t: Time, till_t: Time) -> list[Bar]:
        if not isinstance(from_t, Time) or not isinstance(till_t, Time):
            raise TypeError("Expected Time instances for from_t and till_t")

        if from_t > till_t:
            raise ValueError("Chart select from_t > till_t")

        left = bisect_left(self._bars, from_t, key=lambda b: b.t)
        right = bisect_right(self._bars, till_t, key=lambda b: b.t)

        return self._bars[left:right]

    def upsert(self, bar: Bar) -> None:
        if not isinstance(bar, Bar):
            raise TypeError(f"Expected Bar, got {type(bar).__name__}")

        # 1. График пустой — добавляем первый бар.
        if not self._bars:
            self._bars.append(bar)
            return

        # 2. Бар новее последнего — добавляем в конец.
        if bar.t > self._bars[-1].t:
            self._bars.append(bar)
            return

        # 3. Ищем позицию бара по timestamp.
        index = bisect_left(self._bars, bar.t, key=lambda b: b.t)

        # 4. Бар с таким timestamp уже есть — заменяем.
        if index < len(self._bars) and self._bars[index].t == bar.t:
            self._bars[index] = bar
            return

        # 5. Бара с таким timestamp нет — вставляем в правильное место.
        self._bars.insert(index, bar)
