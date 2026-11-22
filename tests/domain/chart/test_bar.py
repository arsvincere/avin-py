# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.chart.bar_kind import BarKind
from avin.domain.price import Price
from avin.domain.price_range import PriceRange
from avin.domain.time import Time


class TestBar:
    def test_creation_str_and_properties(self) -> None:
        t = Time.from_str("2026-01-01 10:00")
        bar = Bar(t=t, o=100.0, h=110.0, l=95.0, c=105.0, v=1500.5)

        assert bar.t == t
        assert bar.dt == t.dt()
        assert bar.o == 100.0
        assert bar.h == 110.0
        assert bar.l == 95.0
        assert bar.c == 105.0
        assert bar.v == 1500.5
        assert (
            str(bar) == "Bar 2026-01-01 10:00 100.0 110.0 95.0 105.0 1500.5"
        )

    def test_bull_bar_ranges_and_kind(self) -> None:
        t = Time.from_str("2026-01-01 10:00")
        bar = Bar(t=t, o=100.0, h=115.0, l=90.0, c=110.0, v=500.0)

        assert bar.kind is BarKind.BULL
        assert bar.is_bull() is True
        assert bar.is_bear() is False
        assert bar.is_neutral() is False

        assert bar.range() == PriceRange(
            Price.from_float(90.0), Price.from_float(115.0)
        )
        assert bar.body() == PriceRange(
            Price.from_float(100.0), Price.from_float(110.0)
        )
        assert bar.lower() == PriceRange(
            Price.from_float(90.0), Price.from_float(100.0)
        )
        assert bar.upper() == PriceRange(
            Price.from_float(110.0), Price.from_float(115.0)
        )

    def test_bear_bar_ranges_and_kind(self) -> None:
        t = Time.from_str("2026-01-01 10:00")
        bar = Bar(t=t, o=110.0, h=115.0, l=90.0, c=100.0, v=500.0)

        assert bar.kind is BarKind.BEAR
        assert bar.is_bull() is False
        assert bar.is_bear() is True
        assert bar.is_neutral() is False

        assert bar.range() == PriceRange(
            Price.from_float(90.0), Price.from_float(115.0)
        )
        assert bar.body() == PriceRange(
            Price.from_float(100.0), Price.from_float(110.0)
        )
        assert bar.lower() == PriceRange(
            Price.from_float(90.0), Price.from_float(100.0)
        )
        assert bar.upper() == PriceRange(
            Price.from_float(110.0), Price.from_float(115.0)
        )

    def test_neutral_doji_bar(self) -> None:
        t = Time.from_str("2026-01-01 10:00")
        bar = Bar(t=t, o=100.0, h=105.0, l=95.0, c=100.0, v=0.0)

        assert bar.kind is BarKind.NEUTRAL
        assert bar.is_bull() is False
        assert bar.is_bear() is False
        assert bar.is_neutral() is True

        assert bar.range() == PriceRange(
            Price.from_float(95.0), Price.from_float(105.0)
        )
        assert bar.body() == PriceRange(
            Price.from_float(100.0), Price.from_float(100.0)
        )
        assert bar.lower() == PriceRange(
            Price.from_float(95.0), Price.from_float(100.0)
        )
        assert bar.upper() == PriceRange(
            Price.from_float(100.0), Price.from_float(105.0)
        )

    def test_contains_price(self) -> None:
        bar = Bar(t=Time(0), o=100.0, h=110.0, l=90.0, c=105.0, v=10.0)

        assert (89.99 in bar) is False
        assert (90.0 in bar) is True
        assert (102.5 in bar) is True
        assert (110.0 in bar) is True
        assert (110.01 in bar) is False

    def test_join_bars(self) -> None:
        t1 = Time.from_str("2026-01-01 10:00")
        t2 = Time.from_str("2026-01-01 10:05")
        b1 = Bar(t=t1, o=100.0, h=108.0, l=98.0, c=105.0, v=200.0)
        b2 = Bar(t=t2, o=105.0, h=112.0, l=95.0, c=102.0, v=350.0)

        joined = Bar.join(b1, b2)

        assert joined == Bar(
            t=t1,
            o=100.0,
            h=112.0,
            l=95.0,
            c=102.0,
            v=550.0,
        )

    def test_join_reverse_order_raises_value_error(self) -> None:
        t1 = Time.from_str("2026-01-01 10:00")
        t2 = Time.from_str("2026-01-01 10:05")
        b1 = Bar(t=t1, o=100.0, h=105.0, l=95.0, c=102.0, v=10.0)
        b2 = Bar(t=t2, o=102.0, h=106.0, l=98.0, c=104.0, v=20.0)

        with pytest.raises(
            ValueError, match="Cannot join bars in reverse order"
        ):
            Bar.join(b2, b1)

    def test_immutability(self) -> None:
        bar = Bar(t=Time(0), o=100.0, h=110.0, l=90.0, c=105.0, v=10.0)
        with pytest.raises(FrozenInstanceError):
            bar.c = 108.0  # type: ignore[misc]

    @pytest.mark.parametrize(
        ("o", "h", "l", "c", "v", "expected_msg"),
        [
            (115.0, 110.0, 90.0, 100.0, 10.0, "Bar open is outside range"),
            (85.0, 110.0, 90.0, 100.0, 10.0, "Bar open is outside range"),
            (100.0, 110.0, 90.0, 115.0, 10.0, "Bar close is outside range"),
            (100.0, 110.0, 90.0, 85.0, 10.0, "Bar close is outside range"),
            (
                100.0,
                90.0,
                110.0,
                100.0,
                10.0,
                "Bar open is outside range",
            ),  # l > h
            (100.0, 110.0, 90.0, 105.0, -1.0, "Bar volume is negative"),
        ],
    )
    def test_invalid_ohlcv_raises_value_error(
        self,
        o: float,
        h: float,
        l: float,  # noqa: E741
        c: float,
        v: float,
        expected_msg: str,
    ) -> None:
        with pytest.raises(ValueError, match=expected_msg):
            Bar(t=Time(0), o=o, h=h, l=l, c=c, v=v)

    @pytest.mark.parametrize(
        "non_finite", [float("nan"), float("inf"), float("-inf")]
    )
    def test_non_finite_values_raise_value_error(
        self, non_finite: float
    ) -> None:
        with pytest.raises(ValueError, match="must be finite"):
            Bar(t=Time(0), o=100.0, h=110.0, l=90.0, c=105.0, v=non_finite)
