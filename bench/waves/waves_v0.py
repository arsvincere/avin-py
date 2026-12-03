# ────────────────────────────────────────────────────────────────────────────
#  Alex Avin
#  Эталонный вариант прямого расчета в лоб
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import csv
import time
from collections.abc import Sequence
from enum import IntEnum
from pathlib import Path
from typing import override

import msgspec
import plotly.graph_objects as go
from avin import Asset
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.indicator.base_indicator import BaseIndicator
from avin.domain.market.price import Price
from avin.domain.market.price_range import PriceRange
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame

IID = "BYBIT.PERPETUAL.BTCUSDT"
TF = TimeFrame.M5
FROM_TIME = "2025-01-01 00:00"
TILL_TIME = "2026-01-01 00:00"
COMMENT = "v0"
RESULT_PATH = Path(__file__).parent / "results.csv"


# ----------------------------------------------------------------------------
# Domain models for Waves
# ----------------------------------------------------------------------------


class Rank(IntEnum):
    R1 = 1
    R2 = 2
    R3 = 3
    R4 = 4
    R5 = 5

    @override
    def __str__(self) -> str:
        return self.name

    def next(self) -> Rank | None:
        if self is Rank.R5:
            return None

        return Rank(self.value + 1)

    def prev(self) -> Rank | None:
        if self is Rank.R1:
            return None

        return Rank(self.value - 1)


class ExtremumKind(IntEnum):
    MIN = -1
    MAX = 1

    @override
    def __str__(self) -> str:
        return "Max" if self is ExtremumKind.MAX else "Min"

    @property
    def symbol(self) -> str:
        return "" if self is ExtremumKind.MAX else ""


class TrendKind(IntEnum):
    BEAR = -1
    BULL = 1

    @override
    def __str__(self) -> str:
        return "Bull" if self is TrendKind.BULL else "Bear"


R1, R2, R3, R4, R5 = Rank.R1, Rank.R2, Rank.R3, Rank.R4, Rank.R5
MIN, MAX = ExtremumKind.MIN, ExtremumKind.MAX


class Extremum(msgspec.Struct, frozen=True):
    t: Time
    rank: Rank
    kind: ExtremumKind
    price: float

    @override
    def __str__(self) -> str:
        return f"Extremum {self.t} {self.rank} {self.kind} {self.price}"

    @property
    def ts(self) -> int:
        return self.t.ts

    @property
    def is_min(self) -> bool:
        return self.kind is ExtremumKind.MIN

    @property
    def is_max(self) -> bool:
        return self.kind is ExtremumKind.MAX

    @property
    def is_r1(self) -> bool:
        return self.rank is Rank.R1

    @property
    def is_r2(self) -> bool:
        return self.rank is Rank.R2

    @property
    def is_r3(self) -> bool:
        return self.rank is Rank.R3

    @property
    def is_r4(self) -> bool:
        return self.rank is Rank.R4

    @property
    def is_r5(self) -> bool:
        return self.rank is Rank.R5

    def with_rank(self, rank: Rank) -> Extremum:
        return Extremum(t=self.t, rank=rank, kind=self.kind, price=self.price)


class Trend(msgspec.Struct, frozen=True):
    begin: Extremum
    end: Extremum
    length: int
    vol: float
    kind: TrendKind

    @classmethod
    def from_bars(
        cls, e1: Extremum, e2: Extremum, bars: Sequence[Bar]
    ) -> Trend:
        vol = sum(b.v for b in bars)
        kind = TrendKind.BULL if e1.price < e2.price else TrendKind.BEAR
        return cls(
            begin=e1,
            end=e2,
            length=len(bars),
            vol=vol,
            kind=kind,
        )

    @override
    def __str__(self) -> str:
        sign = "+" if self.is_bull else "-"
        return (
            f"Trend {sign}{self.amp_p}% / {self.length} = {self.speed_p} "
            f"[vol: {self.vol} {self.begin.t} -> {self.end.t}]"
        )

    @property
    def rank(self) -> Rank:
        return Rank(min(self.begin.rank, self.end.rank))

    @property
    def is_bear(self) -> bool:
        return self.kind is TrendKind.BEAR

    @property
    def is_bull(self) -> bool:
        return self.kind is TrendKind.BULL

    @property
    def price_range(self) -> PriceRange:
        low = min(self.begin.price, self.end.price)
        high = max(self.begin.price, self.end.price)
        return PriceRange(Price(low), Price(high))

    @property
    def time_range(self) -> TimeRange:
        return TimeRange(self.begin.t, self.end.t)

    @property
    def amp(self) -> float:
        return abs(self.end.price - self.begin.price)

    @property
    def amp_n(self) -> float:
        return self.amp / self.begin.price

    @property
    def amp_p(self) -> float:
        return round(self.amp_n * 100.0, 2)

    @property
    def speed(self) -> float:
        return self.amp / self.length

    @property
    def speed_n(self) -> float:
        return self.amp_n / self.length

    @property
    def speed_p(self) -> float:
        return round(self.amp_p / self.length, 2)


# ----------------------------------------------------------------------------
# Waves indicator
# ----------------------------------------------------------------------------


class Waves(BaseIndicator):
    def __init__(self, chart: Chart) -> None:
        super().__init__("Waves")
        self._chart = chart

        self._extr: dict[Rank, list[Extremum]] = {r: [] for r in Rank}
        self._extr_now: dict[Rank, Extremum | None] = {r: None for r in Rank}
        self._trends: dict[Rank, list[Trend]] = {r: [] for r in Rank}
        self._trend_now: dict[Rank, Trend | None] = {r: None for r in Rank}

        self._recalc()
        self.watch(chart, on_new=self._on_bar_new)

    def extr(self, rank: Rank, n: int = 0) -> Extremum | None:
        if n == 0:
            return self._extr_now[rank]

        items = self._extr[rank]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def trend(self, rank: Rank, n: int = 0) -> Trend | None:
        if n == 0:
            return self._trend_now[rank]

        items = self._trends[rank]
        if n < 0 or n > len(items):
            return None

        return items[-n]

    def extremums(self, rank: Rank) -> list[Extremum]:
        return self._extr[rank]

    def trends(self, rank: Rank) -> list[Trend]:
        return self._trends[rank]

    def _on_bar_new(self, chart: Chart, bar: Bar) -> None:
        self._recalc()

    def _recalc(self) -> None:
        for r in Rank:
            self._extr[r].clear()
            self._extr_now[r] = None
            self._trends[r].clear()
            self._trend_now[r] = None

        self._calc_r1()
        for r in (R2, R3, R4, R5):
            self._calc_rn(r)

        for r in Rank:
            self._calc_trends(r)

    def _calc_r1(self) -> None:
        bars = self._chart.bars
        if len(bars) < 2:
            return

        prev = bars[0]
        if prev.is_bull:
            now = Extremum(prev.t, R1, MAX, prev.h)
        else:
            now = Extremum(prev.t, R1, MIN, prev.l)

        result: list[Extremum] = []
        for cur in bars[1:]:
            if now.is_max:
                if cur.h > prev.h:
                    now = Extremum(cur.t, R1, MAX, cur.h)
                else:
                    result.append(now)
                    now = Extremum(cur.t, R1, MIN, cur.l)
            else:
                if cur.l < prev.l:
                    now = Extremum(cur.t, R1, MIN, cur.l)
                else:
                    result.append(now)
                    now = Extremum(cur.t, R1, MAX, cur.h)
            prev = cur

        self._extr[R1] = result
        self._extr_now[R1] = now

    def _calc_rn(self, rank: Rank) -> None:
        prev_rank = rank.prev()
        if prev_rank is None:
            return

        src = self._extr[prev_rank]
        if not src:
            return

        now = src[0]
        prev = src[0]
        result: list[Extremum] = []

        for cur in src[1:]:
            if cur.kind is not now.kind:
                prev = cur
                continue

            if now.is_max:
                if cur.price > now.price:
                    now = cur
                else:
                    result.append(now.with_rank(rank))
                    now = prev
                    prev = cur
            else:
                if cur.price < now.price:
                    now = cur
                else:
                    result.append(now.with_rank(rank))
                    now = prev
                    prev = cur

        self._extr[rank] = result
        self._extr_now[rank] = now.with_rank(rank)

    def _calc_trends(self, rank: Rank) -> None:
        extrs = self._extr[rank]
        if len(extrs) < 2:
            if len(extrs) == 1 and self._extr_now[rank] is not None:
                e1 = extrs[0]
                e2 = self._extr_now[rank]
                assert e2 is not None
                self._trend_now[rank] = self._build_trend(e1, e2)
            return

        trends: list[Trend] = []
        for i in range(1, len(extrs)):
            trends.append(self._build_trend(extrs[i - 1], extrs[i]))

        self._trends[rank] = trends

        now_extr = self._extr_now[rank]
        if now_extr is not None:
            self._trend_now[rank] = self._build_trend(extrs[-1], now_extr)

    def _build_trend(self, e1: Extremum, e2: Extremum) -> Trend:
        bars = self._chart.select(e1.t, e2.t)
        return Trend.from_bars(e1, e2, bars)


# ----------------------------------------------------------------------------
# Plotly visualization
# ----------------------------------------------------------------------------

# color, width, marker_size
RANK_STYLES: dict[Rank, tuple[str, float, int]] = {
    R1: ("#AAAAAA", 1.0, 4),
    R2: ("#658594", 1.5, 5),
    R3: ("#7E9CD8", 2.0, 6),
    R4: ("#957FB8", 2.8, 7),
    R5: ("#DCA561", 3.5, 8),
}


def build_figure(chart: Chart, waves: Waves) -> go.Figure:
    bars = chart.bars

    fig = go.Figure()
    fig.add_trace(
        go.Ohlc(
            x=[b.t.dt() for b in bars],
            open=[b.o for b in bars],
            high=[b.h for b in bars],
            low=[b.l for b in bars],
            close=[b.c for b in bars],
            name=str(chart.ticker),
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
            line={"width": 1},
        )
    )

    for rank in Rank:
        extrs = list(waves.extremums(rank))
        now_extr = waves.extr(rank, 0)
        if now_extr is not None:
            extrs.append(now_extr)

        if not extrs:
            continue

        color, width, marker_size = RANK_STYLES[rank]
        visible: bool | str = (
            True if rank in (R2, R3, R4, R5) else "legendonly"
        )

        fig.add_trace(
            go.Scatter(
                x=[e.t.dt() for e in extrs],
                y=[e.price for e in extrs],
                mode="lines+markers",
                name=f"Waves {rank} ({len(extrs)})",
                line={"color": color, "width": width},
                marker={"size": marker_size, "color": color},
                visible=visible,
            )
        )

    fig.update_layout(
        title=f"{chart.iid} — {chart.tf} ({len(chart)} bars)",
        template="plotly_dark",
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
        legend={"orientation": "h", "y": 1.02, "x": 0.0},
        margin={"l": 50, "r": 20, "t": 60, "b": 40},
    )
    return fig


def print_result(row: dict[str, object], waves: Waves) -> None:
    print(f"\nBENCH WAVES: {COMMENT}")
    print("-" * 40)
    print(f"created:   {row['created']}")
    print(f"comment:   {row['comment']}")
    print(f"iid:       {row['iid']}")
    print(f"tf:        {row['tf']}")
    print(f"range:     {row['begin']} -> {row['end']}")
    print(f"bars:      {row['bars']}")
    print()
    print(f"Load:      {row['load_sec']} sec")
    print(f"Calculate: {row['calc_sec']} sec")
    print(f"Total:     {row['total_sec']} sec")
    print()
    for r in Rank:
        extrs = len(waves.extremums(r))
        trends = len(waves.trends(r))
        print(f"{r}:        {extrs} extrs, {trends} trends")


def save_result(row: dict[str, object]) -> None:
    RESULT_PATH.parent.mkdir(parents=True, exist_ok=True)
    exists = RESULT_PATH.exists()

    with RESULT_PATH.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)

    print(f"\nSaved: {RESULT_PATH}")


def main() -> None:
    t0 = time.perf_counter()
    asset = Asset(IID)
    tr = TimeRange(Time.from_str(FROM_TIME), Time.from_str(TILL_TIME))
    chart = asset.load_chart_range(TF, tr)
    t1 = time.perf_counter()

    waves = Waves(chart)
    t2 = time.perf_counter()

    created_at = Time.now()
    row: dict[str, object] = {
        "created": created_at,
        "iid": str(asset.iid),
        "tf": str(chart.tf),
        "begin": tr.begin,
        "end": tr.end,
        "bars": len(chart),
        "load_sec": f"{t1 - t0:.3f}",
        "calc_sec": f"{t2 - t1:.3f}",
        "total_sec": f"{t2 - t0:.3f}",
        "comment": COMMENT,
    }

    print_result(row, waves)
    save_result(row)

    # fig = build_figure(chart, waves)
    # fig.show()


if __name__ == "__main__":
    main()
