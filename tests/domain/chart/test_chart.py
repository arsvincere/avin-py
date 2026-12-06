# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gc
from collections.abc import Sequence

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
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


class _DummyIndicator:
    def __init__(self, name: str = "Dummy") -> None:
        self._id = Id.new()
        self._name = name
        self.new_bars: list[Bar] = []
        self.upd_bars: list[Bar] = []
        self.backfilled: list[list[Bar]] = []

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, _DummyIndicator):
            return NotImplemented

        return self._id == other._id

    def __hash__(self) -> int:
        return hash(self._id)

    @property
    def id(self) -> Id:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    def on_new(self, chart: Chart, bar: Bar) -> None:
        self.new_bars.append(bar)

    def on_upd(self, chart: Chart, bar: Bar) -> None:
        self.upd_bars.append(bar)

    def on_backfill(self, chart: Chart, bars: Sequence[Bar]) -> None:
        self.backfilled.append(list(bars))


class TestChart:
    def test_empty_chart_initialization_and_properties(self) -> None:
        iid = InstrumentId.parse("MOEX.SHARE.SBER")
        chart = Chart(iid=iid, tf=TimeFrame.H1)

        assert chart.iid == iid
        assert chart.ticker == iid.ticker
        assert chart.tf is TimeFrame.H1
        assert chart.bars == []
        assert len(chart) == 0
        assert chart.is_empty is True
        assert chart.first is None
        assert chart.last is None
        assert chart.last_price is None
        assert chart.indicators == []
        assert str(chart) == "Chart SBER 1H"
        assert list(chart) == []

    def test_chart_with_initial_bars_and_indexing(self) -> None:
        iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b2 = _make_bar("2026-01-01 11:00", 105.0)
        b3 = _make_bar("2026-01-01 12:00", 110.0)

        chart = Chart(iid=iid, tf=TimeFrame.H1, bars=[b1, b2, b3])

        assert len(chart) == 3
        assert chart.is_empty is False
        assert chart.first == b1
        assert chart.last == b3
        assert chart.last_price == 110.0
        assert chart[0] == b3
        assert chart[1] == b2
        assert chart[2] == b1
        assert list(chart) == [b1, b2, b3]

        with pytest.raises(IndexError):
            _ = chart[-1]

    def test_add_all_scenarios(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)

        b_10 = _make_bar("2026-01-01 10:00", 100.0)
        b_12 = _make_bar("2026-01-01 12:00", 120.0)
        b_12_updated = _make_bar("2026-01-01 12:00", 125.0)
        b_10_updated = _make_bar("2026-01-01 10:00", 101.0)
        b_11 = _make_bar("2026-01-01 11:00", 110.0)
        b_09 = _make_bar("2026-01-01 09:00", 90.0)

        # 1. Вставка в пустой график
        chart.add(b_10)
        assert chart.bars == [b_10]

        # 2. Добавление более нового бара в конец
        chart.add(b_12)
        assert chart.bars == [b_10, b_12]

        # 3. Обновление текущего последнего бара
        chart.add(b_12_updated)
        assert chart.bars == [b_10, b_12_updated]
        assert chart.last_price == 125.0

        # 4. Обновление исторического бара из прошлого
        chart.add(b_10_updated)
        assert chart.bars == [b_10_updated, b_12_updated]

        # 5. Вставка пропущенного бара в середину и в начало
        chart.add(b_11)
        chart.add(b_09)
        assert chart.bars == [b_09, b_10_updated, b_11, b_12_updated]

    def test_select_and_select_range(self) -> None:
        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b2 = _make_bar("2026-01-01 11:00", 110.0)
        b3 = _make_bar("2026-01-01 12:00", 120.0)
        b4 = _make_bar("2026-01-01 13:00", 130.0)
        chart = Chart(
            InstrumentId.parse("MOEX.SHARE.SBER"),
            TimeFrame.H1,
            [b1, b2, b3, b4],
        )

        # Закрытый отрезок [11:00, 12:00]
        selected = chart.select(
            Time.from_str("2026-01-01 11:00"),
            Time.from_str("2026-01-01 12:00"),
        )
        assert selected == [b2, b3]

        # Полуоткрытый интервал [11:00, 13:00)
        tr = TimeRange(
            Time.from_str("2026-01-01 11:00"),
            Time.from_str("2026-01-01 13:00"),
        )
        assert chart.select_range(tr) == [b2, b3]

        with pytest.raises(ValueError, match="Chart select from_t > till_t"):
            chart.select(
                Time.from_str("2026-01-01 12:00"),
                Time.from_str("2026-01-01 10:00"),
            )

    def test_backfill_and_notifications(self) -> None:
        b3 = _make_bar("2026-01-01 12:00", 120.0)
        b4 = _make_bar("2026-01-01 13:00", 130.0)
        chart = Chart(
            InstrumentId.parse("MOEX.SHARE.SBER"),
            TimeFrame.H1,
            [b3, b4],
        )

        ind = _DummyIndicator()
        chart.add_indicator(ind, on_backfill=ind.on_backfill)

        # Пустой backfill ничего не меняет
        chart.backfill([])
        assert chart.bars == [b3, b4]
        assert ind.backfilled == []

        # Корректный backfill в начало
        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b2 = _make_bar("2026-01-01 11:00", 110.0)
        chart.backfill([b1, b2])

        assert chart.bars == [b1, b2, b3, b4]
        assert ind.backfilled == [[b1, b2]]

        # Ошибка при пересечении границ с первым баром графика
        with pytest.raises(ValueError, match="Backfill bars must precede"):
            chart.backfill([_make_bar("2026-01-01 10:00", 99.0)])

    def test_indicator_notifications_and_remove(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)
        ind = _DummyIndicator()
        chart.add_indicator(ind, on_new=ind.on_new, on_upd=ind.on_upd)

        assert chart.indicators == [ind]

        # Повторное добавление того же индикатора запрещено
        with pytest.raises(ValueError, match="already attached"):
            chart.add_indicator(ind, on_new=ind.on_new)

        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b1_upd = _make_bar("2026-01-01 10:00", 102.0)
        b2 = _make_bar("2026-01-01 11:00", 105.0)

        chart.add(b1)
        chart.add(b1_upd)
        chart.add(b2)
        # Повторный идентичный бар из прошлого не вызывает on_upd
        chart.add(_make_bar("2026-01-01 10:00", 102.0))

        assert ind.new_bars == [b1, b2]
        assert ind.upd_bars == [b1_upd]

        # Удаление индикатора по id
        chart.remove_indicator(ind.id)
        assert chart.indicators == []

        chart.add(_make_bar("2026-01-01 12:00", 110.0))
        assert len(ind.new_bars) == 2

    def test_weak_indicators_cleanup_and_clear(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)
        ind: _DummyIndicator | None = _DummyIndicator()
        chart.add_indicator(ind, on_new=ind.on_new, on_upd=ind.on_upd)

        chart.add(_make_bar("2026-01-01 10:00", 100.0))
        assert len(ind.new_bars) == 1

        # Удаляем единственный сильный указатель — WeakKeyDictionary очистится
        ind = None
        gc.collect()

        assert chart.indicators == []
        chart.add(_make_bar("2026-01-01 11:00", 105.0))
        chart.add(_make_bar("2026-01-01 11:00", 106.0))

        # Проверка clear_indicators
        alive_ind = _DummyIndicator()
        chart.add_indicator(
            alive_ind, on_new=alive_ind.on_new, on_upd=alive_ind.on_upd
        )
        chart.clear_indicators()
        assert chart.indicators == []

        chart.add(_make_bar("2026-01-01 12:00", 110.0))
        assert alive_ind.new_bars == []
