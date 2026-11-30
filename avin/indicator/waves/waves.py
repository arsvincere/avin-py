# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.indicator.base_indicator import BaseIndicator
from avin.indicator.waves.extremum import Extremum
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank
from avin.indicator.waves.trend import Trend
from avin.indicator.waves.trend_kind import TrendKind

R1, R2, R3, R4, R5 = Rank.R1, Rank.R2, Rank.R3, Rank.R4, Rank.R5
_RANKS: tuple[Rank, ...] = (R1, R2, R3, R4, R5)
MIN, MAX = ExtremumKind.MIN, ExtremumKind.MAX


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._prev_bar: Bar | None = None
        self._bar_idx: int = -1
        self._cum_vol: list[float] = []

        self._extr: list[list[Extremum]] = [[] for _ in range(5)]
        self._extr_prev: list[Extremum | None] = [None] * 5

        push_bar = self._push_bar
        for bar in chart.bars:
            push_bar(bar)

        self.watch(chart, on_new=self._on_bar_new)

    def extr(self, rank: Rank, n: int = 0) -> Extremum | None:
        items = self._extr[rank - 1]
        if n < 0 or n >= len(items):
            return None

        return items[-n - 1]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        extrs = self._extr[rank - 1]
        if n < 0 or n + 1 >= len(extrs):
            return None

        return self._build_trend(extrs[-n - 2], extrs[-n - 1])

    def extremums(self, rank: Rank) -> list[Extremum]:
        return self._extr[rank - 1][:-1]

    def trends(self, rank: Rank) -> list[Trend]:
        extrs = self._extr[rank - 1]
        closed_count = len(extrs) - 1
        if closed_count < 2:
            return []

        build = self._build_trend
        return [build(extrs[i - 1], extrs[i]) for i in range(1, closed_count)]

    def _on_bar_new(self, chart: Chart, bar: Bar) -> None:
        self._push_bar(bar)

    def _push_bar(self, bar: Bar) -> None:
        self._bar_idx += 1
        idx = self._bar_idx
        cum_vol = self._cum_vol
        prev_vol = cum_vol[-1] if cum_vol else 0.0
        cum_vol.append(prev_vol + bar.v)

        prev = self._prev_bar
        extrs = self._extr[0]
        if prev is None:
            self._prev_bar = bar
            if bar.c >= bar.o:
                extrs.append(Extremum(bar.t, R1, MAX, bar.h, idx))
            else:
                extrs.append(Extremum(bar.t, R1, MIN, bar.l, idx))
            return

        now = extrs[-1]
        if now.kind is MAX:
            if bar.h > prev.h:
                extrs[-1] = Extremum(bar.t, R1, MAX, bar.h, idx)
            else:
                self._commit_extr(
                    0, now, Extremum(bar.t, R1, MIN, bar.l, idx)
                )
        elif bar.l < prev.l:
            extrs[-1] = Extremum(bar.t, R1, MIN, bar.l, idx)
        else:
            self._commit_extr(0, now, Extremum(bar.t, R1, MAX, bar.h, idx))

        self._prev_bar = bar

    def _commit_extr(
        self, lvl: int, closed_extr: Extremum, next_extr: Extremum
    ) -> None:
        self._extr[lvl].append(next_extr)

        if lvl < 4:
            self._push_rn(lvl + 1, closed_extr)

    def _push_rn(self, lvl: int, cur: Extremum) -> None:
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

    def _build_trend(self, e1: Extremum, e2: Extremum) -> Trend:
        length = e2.idx - e1.idx + 1
        vol = self._cum_vol[e2.idx] - (
            self._cum_vol[e1.idx - 1] if e1.idx > 0 else 0.0
        )
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return Trend(
            begin=e1,
            end=e2,
            length=length,
            vol=vol,
            kind=kind,
        )
