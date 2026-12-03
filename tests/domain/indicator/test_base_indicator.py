# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import uuid

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.indicator.base_indicator import BaseIndicator
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame


def _make_bar(time_str: str, close: float = 100.0) -> Bar:
    return Bar(
        t=Time.from_str(time_str),
        o=close,
        h=close + 5.0,
        l=close - 5.0,
        c=close,
        v=10.0,
    )


class _DummyIndicator(BaseIndicator):
    def __init__(self, chart_a: Chart, chart_b: Chart | None = None) -> None:
        super().__init__("Dummy")
        self.new_events: list[tuple[Chart, Bar]] = []
        self.upd_events: list[tuple[Chart, Bar]] = []

        self.watch(chart_a, on_new=self._on_new, on_upd=self._on_upd)
        if chart_b is not None:
            self.watch(chart_b, on_new=self._on_new, on_upd=self._on_upd)

    def _on_new(self, chart: Chart, bar: Bar) -> None:
        self.new_events.append((chart, bar))

    def _on_upd(self, chart: Chart, bar: Bar) -> None:
        self.upd_events.append((chart, bar))


def test_base_indicator_cannot_be_instantiated_directly() -> None:
    with pytest.raises(TypeError):
        BaseIndicator("Base")  # type: ignore[abstract]


def test_base_indicator_id_and_name() -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    chart = Chart(iid, TimeFrame.H1)

    ind_1 = _DummyIndicator(chart)
    ind_2 = _DummyIndicator(chart)

    assert ind_1.name == "Dummy"
    assert str(ind_1) == "Dummy"
    assert uuid.UUID(ind_1.id).version == 4
    assert ind_1.id != ind_2.id


def test_watch_and_detach_across_multiple_charts() -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    chart_h1 = Chart(iid, TimeFrame.H1)
    chart_m5 = Chart(iid, TimeFrame.M5)
    ind = _DummyIndicator(chart_h1, chart_m5)

    b1 = _make_bar("2026-01-01 10:00", 100.0)
    b1_upd = _make_bar("2026-01-01 10:00", 105.0)
    b2 = _make_bar("2026-01-01 10:05", 110.0)

    chart_h1.add(b1)
    chart_h1.add(b1_upd)
    chart_m5.add(b2)

    assert ind.new_events == [(chart_h1, b1), (chart_m5, b2)]
    assert ind.upd_events == [(chart_h1, b1_upd)]

    # Отписываемся от всех графиков сразу
    ind.detach()
    ind.detach()  # Повторный вызов безопасен

    chart_h1.add(_make_bar("2026-01-01 11:00", 120.0))
    chart_m5.add(_make_bar("2026-01-01 10:10", 115.0))

    assert len(ind.new_events) == 2
    assert len(ind.upd_events) == 1
