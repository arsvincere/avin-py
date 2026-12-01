# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from bisect import bisect_left

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.indicator.base_indicator import BaseIndicator
from avin.indicator.waves.extremum import Extr
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank
from avin.indicator.waves.trend import Trend
from avin.indicator.waves.trend_kind import TrendKind

R0, R1, R2, R3, R4 = Rank.R0, Rank.R1, Rank.R2, Rank.R3, Rank.R4
_RANKS: tuple[Rank, ...] = (R0, R1, R2, R3, R4)
MIN, MAX = ExtremumKind.MIN, ExtremumKind.MAX


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._prev_bar: Bar | None = None
        self._bar_idx: int = -1
        self._cum_vol: list[float] = []
        self._cum_val: list[float] = []

        self._extr: list[list[Extr]] = [[] for _ in range(5)]
        self._extr_prev: list[Extr | None] = [None] * 5

        for bar in chart.bars:
            self._push_bar(bar)

        self.watch(chart, on_new=self._on_bar_new)

    def extr(self, rank: Rank, n: int = 0) -> Extr | None:
        items = self._extr[rank]
        if n < 0 or n >= len(items):
            return None

        return items[-n - 1]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        extrs = self._extr[rank]
        if n < 0 or n + 1 >= len(extrs):
            return None

        return self._build_trend(extrs[-n - 2], extrs[-n - 1])

    def extrs(self, rank: Rank) -> list[Extr]:
        return self._extr[rank][:-1]

    def trends(self, rank: Rank) -> list[Trend]:
        extrs = self._extr[rank]
        closed_count = len(extrs) - 1
        if closed_count < 2:
            return []

        build = self._build_trend
        return [build(extrs[i - 1], extrs[i]) for i in range(1, closed_count)]

    def sub_trends(self, t: Trend) -> list[Trend]:
        sub_rank = t.rank.prev()
        if sub_rank is None:
            raise ValueError("R0 trend has no child trends")

        extrs = self._extr[sub_rank]
        i_begin = bisect_left(extrs, t.begin.idx, key=lambda e: e.idx)
        i_end = bisect_left(extrs, t.end.idx, key=lambda e: e.idx)

        return [
            self._build_trend(extrs[i - 1], extrs[i])
            for i in range(i_begin + 1, i_end + 1)
        ]

    def waves(self, t: Trend) -> int:
        sub_rank = t.rank.prev()
        if sub_rank is None:
            raise ValueError("R0 trend has no sub-moves")

        extrs = self._extr[sub_rank]
        i_begin = bisect_left(extrs, t.begin.idx, key=lambda e: e.idx)
        i_end = bisect_left(extrs, t.end.idx, key=lambda e: e.idx)

        return (i_end - i_begin + 1) // 2

    def _on_bar_new(self, chart: Chart, bar: Bar) -> None:
        self._push_bar(bar)

    def _push_bar(self, bar: Bar) -> None:
        self._bar_idx += 1
        idx = self._bar_idx

        cum_vol = self._cum_vol
        prev_vol = cum_vol[-1] if cum_vol else 0.0
        cum_vol.append(prev_vol + bar.v)

        cum_val = self._cum_val
        prev_val = cum_val[-1] if cum_val else 0.0
        cum_val.append(prev_val + bar.v * bar.c)

        prev = self._prev_bar
        extrs = self._extr[0]
        if prev is None:
            self._prev_bar = bar
            if bar.c >= bar.o:
                extrs.append(Extr(bar.t, R0, MAX, bar.h, idx))
            else:
                extrs.append(Extr(bar.t, R0, MIN, bar.l, idx))
            return

        now = extrs[-1]
        if now.kind is MAX:
            if bar.h > prev.h:
                extrs[-1] = Extr(bar.t, R0, MAX, bar.h, idx)
            else:
                self._commit_extr(0, now, Extr(bar.t, R0, MIN, bar.l, idx))
        elif bar.l < prev.l:
            extrs[-1] = Extr(bar.t, R0, MIN, bar.l, idx)
        else:
            self._commit_extr(0, now, Extr(bar.t, R0, MAX, bar.h, idx))

        self._prev_bar = bar

    def _commit_extr(
        self, lvl: int, closed_extr: Extr, next_extr: Extr
    ) -> None:
        self._extr[lvl].append(next_extr)

        if lvl < 4:
            self._push_extr_rn(lvl + 1, closed_extr)

    def _push_extr_rn(self, lvl: int, cur: Extr) -> None:
        rank = _RANKS[lvl]
        extrs = self._extr[lvl]
        extr_prev = self._extr_prev

        if not extrs:
            extr_prev[lvl] = cur
            extrs.append(cur.with_rank(rank))
            return

        now = extrs[-1]
        if cur.kind is not now.kind:
            extr_prev[lvl] = cur
            return

        if now.kind is MAX:
            if cur.price > now.price:
                extrs[-1] = cur.with_rank(rank)
            else:
                prev = extr_prev[lvl]
                assert prev is not None
                self._commit_extr(lvl, now, prev.with_rank(rank))
                extr_prev[lvl] = cur
        elif cur.price < now.price:
            extrs[-1] = cur.with_rank(rank)
        else:
            prev = extr_prev[lvl]
            assert prev is not None
            self._commit_extr(lvl, now, prev.with_rank(rank))
            extr_prev[lvl] = cur

    def _build_trend(self, e1: Extr, e2: Extr) -> Trend:
        length = e2.idx - e1.idx + 1
        vol = self._cum_vol[e2.idx] - (
            self._cum_vol[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        val = self._cum_val[e2.idx] - (
            self._cum_val[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return Trend(
            begin=e1,
            end=e2,
            length=length,
            vol=vol,
            val=val,
            kind=kind,
        )
