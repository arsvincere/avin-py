# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import weakref
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator
from typing import overload

from avin.domain.chart.bar import Bar
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame

BarCallback = Callable[["Chart", Bar], None]
_WeakBarCallback = weakref.ref[BarCallback]


class Chart:
    def __init__(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars: list[Bar] | None = None,
    ) -> None:
        self._iid = iid
        self._tf = tf
        self._bars: list[Bar] = bars if bars is not None else []
        self._on_new: list[_WeakBarCallback] = []
        self._on_upd: list[_WeakBarCallback] = []

    def __len__(self) -> int:
        return len(self._bars)

    def __iter__(self) -> Iterator[Bar]:
        return iter(self._bars)

    @overload
    def __getitem__(self, index: int) -> Bar: ...

    @overload
    def __getitem__(self, index: slice) -> list[Bar]: ...

    def __getitem__(self, index: int | slice) -> Bar | list[Bar]:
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
        if from_t > till_t:
            raise ValueError("Chart select from_t > till_t")

        left = bisect_left(self._bars, from_t, key=lambda b: b.t)
        right = bisect_right(self._bars, till_t, key=lambda b: b.t)

        return self._bars[left:right]

    def select_range(self, time_range: TimeRange) -> list[Bar]:
        left = bisect_left(self._bars, time_range.begin, key=lambda b: b.t)
        right = bisect_left(self._bars, time_range.end, key=lambda b: b.t)

        return self._bars[left:right]

    def subscribe(
        self,
        on_new: BarCallback | None = None,
        on_upd: BarCallback | None = None,
    ) -> Callable[[], None]:
        weak_new = _make_weak(on_new) if on_new is not None else None
        weak_upd = _make_weak(on_upd) if on_upd is not None else None

        if weak_new is not None:
            self._on_new.append(weak_new)
        if weak_upd is not None:
            self._on_upd.append(weak_upd)

        def unsubscribe() -> None:
            if weak_new is not None and weak_new in self._on_new:
                self._on_new.remove(weak_new)
            if weak_upd is not None and weak_upd in self._on_upd:
                self._on_upd.remove(weak_upd)

        return unsubscribe

    def clear_subscribers(self) -> None:
        self._on_new.clear()
        self._on_upd.clear()

    def add(self, bar: Bar) -> None:
        # 1. График пустой — добавляем первый бар.
        if not self._bars:
            self._bars.append(bar)
            self._notify_new(bar)
            return

        last_bar = self._bars[-1]

        # 2. Самый частый случай — обновление текущего последнего бара.
        if bar.t == last_bar.t:
            self._bars[-1] = bar
            self._notify_upd(bar)
            return

        # 3. Новый правый бар — добавляем в конец.
        if bar.t > last_bar.t:
            self._bars.append(bar)
            self._notify_new(bar)
            return

        # 4. Редкий случай — бар из прошлого: ищем позицию через bisect.
        index = bisect_left(self._bars, bar.t, key=lambda b: b.t)
        if self._bars[index].t == bar.t:
            if self._bars[index] == bar:
                return
            self._bars[index] = bar
            self._notify_upd(bar)
            return

        # 5. Бара с таким timestamp нет — вставляем в историю.
        self._bars.insert(index, bar)
        self._notify_upd(bar)

    def _notify_new(self, bar: Bar) -> None:
        if not self._on_new:
            return

        alive: list[_WeakBarCallback] = []
        for weak_cb in self._on_new:
            callback = weak_cb()
            if callback is not None:
                alive.append(weak_cb)
                callback(self, bar)

        self._on_new = alive

    def _notify_upd(self, bar: Bar) -> None:
        if not self._on_upd:
            return

        alive: list[_WeakBarCallback] = []
        for weak_cb in self._on_upd:
            callback = weak_cb()
            if callback is not None:
                alive.append(weak_cb)
                callback(self, bar)

        self._on_upd = alive


def _make_weak(callback: BarCallback) -> _WeakBarCallback:
    if hasattr(callback, "__self__"):
        return weakref.WeakMethod(callback)  # type: ignore[arg-type]

    return weakref.ref(callback)
