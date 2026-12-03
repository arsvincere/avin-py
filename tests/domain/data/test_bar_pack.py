# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.bar_pack import BarPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.domain.time.year import Year


def _make_instrument() -> InstrumentInfo:
    return InstrumentInfo(
        provider=Provider.TBANK,
        iid=InstrumentId.parse("MOEX.SHARE.SBER"),
        name="Сбер Банк",
        currency="RUB",
        price_step=Price(0.01),
        quantity_step=Quantity(10),
        raw_info={},
    )


def _make_bar(time_str: str) -> Bar:
    return Bar(
        t=Time.from_str(time_str),
        o=10.0,
        h=11.0,
        l=9.0,
        c=10.5,
        v=100.0,
    )


def _make_range() -> TimeRange:
    return TimeRange(
        Time.from_str("2026-01-01 10:00"),
        Time.from_str("2026-01-01 11:00"),
    )


class TestBarPack:
    def test_valid_pack(self) -> None:
        inst = _make_instrument()
        tf = TimeFrame.M1
        tr = _make_range()
        bars = [
            _make_bar("2026-01-01 10:00"),
            _make_bar("2026-01-01 10:01"),
            _make_bar("2026-01-01 10:02"),
        ]

        pack = BarPack(inst, tf, tr, bars)

        assert pack.instrument == inst
        assert pack.tf is TimeFrame.M1
        assert pack.time_range == tr
        assert pack.year == Year(2026)
        assert len(pack) == 3
        assert pack.is_empty is False
        assert pack.bars == bars
        assert list(pack) == bars
        assert (
            str(pack) == "BarPack(MOEX.SHARE.SBER, 1M, "
            "[2026-01-01 10:00, 2026-01-01 11:00), len=3)"
        )

    def test_empty_pack_is_allowed(self) -> None:
        pack = BarPack(_make_instrument(), TimeFrame.M1, _make_range(), [])

        assert len(pack) == 0
        assert pack.is_empty is True
        assert pack.bars == []
        assert pack.year == Year(2026)

    def test_full_year_range_is_allowed(self) -> None:
        year = Year(2026)
        tr = TimeRange(year.begin, year.end)
        pack = BarPack(_make_instrument(), TimeFrame.M1, tr, [])

        assert pack.year == Year(2026)

    def test_reject_empty_time_range(self) -> None:
        t = Time.from_str("2026-01-01 10:00")
        tr = TimeRange(t, t)

        with pytest.raises(ValueError, match="time_range cannot be empty"):
            BarPack(_make_instrument(), TimeFrame.M1, tr, [])

    def test_reject_multi_year_time_range(self) -> None:
        tr = TimeRange(
            Time.from_str("2025-12-31 23:00"),
            Time.from_str("2026-01-01 01:00"),
        )

        with pytest.raises(ValueError, match="cannot span multiple years"):
            BarPack(_make_instrument(), TimeFrame.M1, tr, [])

    def test_bars_returns_defensive_copy(self) -> None:
        bars = [_make_bar("2026-01-01 10:00")]
        pack = BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

        copied = pack.bars
        copied.clear()

        assert len(pack) == 1

    def test_reject_unsorted_bars(self) -> None:
        bars = [
            _make_bar("2026-01-01 10:00"),
            _make_bar("2026-01-01 10:02"),
            _make_bar("2026-01-01 10:01"),
        ]

        with pytest.raises(ValueError, match="Bars must be sorted by time"):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

    def test_reject_duplicate_times(self) -> None:
        bars = [
            _make_bar("2026-01-01 10:00"),
            _make_bar("2026-01-01 10:01"),
            _make_bar("2026-01-01 10:01"),
        ]

        with pytest.raises(ValueError, match="Bars contain duplicate times"):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

    def test_reject_outside_range_left(self) -> None:
        bars = [
            _make_bar("2026-01-01 09:59"),
            _make_bar("2026-01-01 10:00"),
        ]

        with pytest.raises(ValueError, match="outside pack range"):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

    def test_reject_outside_range_right(self) -> None:
        bars = [
            _make_bar("2026-01-01 10:00"),
            _make_bar("2026-01-01 11:00"),
        ]

        with pytest.raises(ValueError, match="outside pack range"):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

    def test_reject_misaligned_time(self) -> None:
        bars = [
            _make_bar("2026-01-01 10:00"),
            _make_bar("2026-01-01 10:01:30"),
            _make_bar("2026-01-01 10:02"),
        ]

        with pytest.raises(ValueError, match="not aligned to timeframe"):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), bars)

    @pytest.mark.parametrize(
        ("bar", "match"),
        [
            (
                Bar(
                    Time.from_str("2026-01-01 10:00"),
                    float("nan"),
                    11.0,
                    9.0,
                    10.5,
                    100.0,
                ),
                "must be finite",
            ),
            (
                Bar(
                    Time.from_str("2026-01-01 10:00"),
                    12.0,
                    11.0,
                    9.0,
                    10.5,
                    100.0,
                ),
                "Bar open is outside range",
            ),
            (
                Bar(
                    Time.from_str("2026-01-01 10:00"),
                    10.0,
                    11.0,
                    9.0,
                    8.5,
                    100.0,
                ),
                "Bar close is outside range",
            ),
            (
                Bar(
                    Time.from_str("2026-01-01 10:00"),
                    10.0,
                    11.0,
                    9.0,
                    10.5,
                    -1.0,
                ),
                "Bar volume is negative",
            ),
        ],
    )
    def test_reject_invalid_ohlcv(self, bar: Bar, match: str) -> None:
        with pytest.raises(ValueError, match=match):
            BarPack(_make_instrument(), TimeFrame.M1, _make_range(), [bar])
