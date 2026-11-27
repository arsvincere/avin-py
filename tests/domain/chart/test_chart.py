# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.chart import Chart
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.timeframe import TimeFrame


def _make_bar(time_str: str, close: float = 100.0) -> Bar:
    return Bar(
        t=Time.from_str(time_str),
        o=close,
        h=close + 5.0,
        l=close - 5.0,
        c=close,
        v=10.0,
    )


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
        assert str(chart) == "Chart SBER 1H"
        assert list(chart) == []

    def test_chart_with_initial_bars_and_indexing(self) -> None:
        iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b2 = _make_bar("2026-01-01 11:00", 105.0)
        b3 = _make_bar("2026-01-01 12:00", 110.0)

        source_list = [b1, b2, b3]
        chart = Chart(iid=iid, tf=TimeFrame.H1, bars=source_list)

        # Изменение исходного списка не должно влиять
        # на внутренний список Chart
        source_list.clear()

        assert len(chart) == 3
        assert chart.is_empty is False
        assert chart.first == b1
        assert chart.last == b3
        assert chart.last_price == 110.0
        assert chart[0] == b1
        assert chart[-1] == b3
        assert chart[0:2] == [b1, b2]
        assert list(chart) == [b1, b2, b3]

    def test_init_unsorted_or_duplicate_bars_raises_value_error(self) -> None:
        iid = InstrumentId.parse("MOEX.SHARE.SBER")
        b1 = _make_bar("2026-01-01 10:00")
        b2 = _make_bar("2026-01-01 11:00")

        # Обратный порядок
        with pytest.raises(
            ValueError, match="Bars must be strictly sorted by time"
        ):
            Chart(iid=iid, tf=TimeFrame.H1, bars=[b2, b1])

        # Дубликат timestamp
        with pytest.raises(
            ValueError, match="Bars must be strictly sorted by time"
        ):
            Chart(iid=iid, tf=TimeFrame.H1, bars=[b1, b1])

    @pytest.mark.parametrize(
        ("iid", "tf", "bars", "expected_msg"),
        [
            (
                "MOEX.SHARE.SBER",
                TimeFrame.H1,
                None,
                "Expected InstrumentId, got str",
            ),
            (
                InstrumentId.parse("MOEX.SHARE.SBER"),
                "1H",
                None,
                "Expected TimeFrame, got str",
            ),
            (
                InstrumentId.parse("MOEX.SHARE.SBER"),
                TimeFrame.H1,
                ["not_a_bar"],
                "Expected Bar, got str",
            ),
        ],
    )
    def test_init_invalid_types_raise_type_error(
        self, iid: object, tf: object, bars: object, expected_msg: str
    ) -> None:
        with pytest.raises(TypeError, match=expected_msg):
            Chart(iid, tf, bars)  # type: ignore[arg-type]

    @pytest.mark.parametrize("invalid_index", ["0", 1.5, None])
    def test_getitem_invalid_index_raises_type_error(
        self, invalid_index: object
    ) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)
        expected_type = type(invalid_index).__name__

        with pytest.raises(
            TypeError,
            match=f"Chart index must be int or slice, got {expected_type}",
        ):
            _ = chart[invalid_index]  # type: ignore[index]

    def test_upsert_all_five_scenarios(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)

        b_10 = _make_bar("2026-01-01 10:00", 100.0)
        b_12 = _make_bar("2026-01-01 12:00", 120.0)
        b_12_updated = _make_bar("2026-01-01 12:00", 125.0)
        b_11 = _make_bar("2026-01-01 11:00", 110.0)
        b_09 = _make_bar("2026-01-01 09:00", 90.0)

        # 1. Вставка в пустой график
        chart.upsert(b_10)
        assert chart.bars == [b_10]

        # 2. Добавление более нового бара в конец
        chart.upsert(b_12)
        assert chart.bars == [b_10, b_12]

        # 3. Обновление существующего последнего бара (стриминг текущего бара)
        chart.upsert(b_12_updated)
        assert chart.bars == [b_10, b_12_updated]
        assert chart.last_price == 125.0

        # 4. Вставка пропущенного бара в середину
        chart.upsert(b_11)
        assert chart.bars == [b_10, b_11, b_12_updated]

        # 5. Вставка более старого бара в самое начало
        chart.upsert(b_09)
        assert chart.bars == [b_09, b_10, b_11, b_12_updated]

    def test_upsert_invalid_type_raises_type_error(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)
        with pytest.raises(TypeError, match="Expected Bar, got str"):
            chart.upsert("not_a_bar")  # type: ignore[arg-type]

    def test_select_inclusive_boundaries_and_empty_results(self) -> None:
        b1 = _make_bar("2026-01-01 10:00", 100.0)
        b2 = _make_bar("2026-01-01 11:00", 110.0)
        b3 = _make_bar("2026-01-01 12:00", 120.0)
        b4 = _make_bar("2026-01-01 13:00", 130.0)
        chart = Chart(
            InstrumentId.parse("MOEX.SHARE.SBER"),
            TimeFrame.H1,
            [b1, b2, b3, b4],
        )

        # Включает обе границы [11:00, 12:00]
        selected = chart.select(
            Time.from_str("2026-01-01 11:00"),
            Time.from_str("2026-01-01 12:00"),
        )
        assert selected == [b2, b3]

        # Выборка одной точки
        single = chart.select(
            Time.from_str("2026-01-01 11:00"),
            Time.from_str("2026-01-01 11:00"),
        )
        assert single == [b2]

        # Диапазон вне данных графика
        empty_before = chart.select(
            Time.from_str("2026-01-01 08:00"),
            Time.from_str("2026-01-01 09:00"),
        )
        assert empty_before == []

        # Диапазон между существующими барами
        empty_gap = chart.select(
            Time.from_str("2026-01-01 10:15"),
            Time.from_str("2026-01-01 10:45"),
        )
        assert empty_gap == []

    def test_select_invalid_args_raise_errors(self) -> None:
        chart = Chart(InstrumentId.parse("MOEX.SHARE.SBER"), TimeFrame.H1)
        t1 = Time.from_str("2026-01-01 12:00")
        t2 = Time.from_str("2026-01-01 10:00")

        with pytest.raises(ValueError, match="Chart select from_t > till_t"):
            chart.select(t1, t2)

        with pytest.raises(TypeError, match="Expected Time instances"):
            chart.select("2026-01-01 10:00", t1)  # type: ignore[arg-type]
