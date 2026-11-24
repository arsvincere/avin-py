# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year


@pytest.mark.parametrize("val", [1970, 2025, 2026, 9998])
def test_year_valid(val: int) -> None:
    y = Year(val)
    assert y.value == val
    assert str(y) == str(val)
    assert y.key() == str(val)


@pytest.mark.parametrize("bad_val", ["2025", 2025.0, True, False, None])
def test_year_invalid_type(bad_val: object) -> None:
    with pytest.raises(TypeError, match="Expected int"):
        Year(bad_val)  # type: ignore[arg-type]


@pytest.mark.parametrize("out_of_range", [0, -2025, 1969, 9999])
def test_year_out_of_range(out_of_range: int) -> None:
    with pytest.raises(ValueError, match="Year must be in"):
        Year(out_of_range)


def test_year_ordering_and_equality() -> None:
    y2024 = Year(2024)
    y2025 = Year(2025)

    assert y2024 < y2025
    assert y2025 > y2024
    assert y2025 == Year(2025)
    assert len({y2024, y2025, Year(2025)}) == 2


@pytest.mark.parametrize(
    ("raw_key", "expected"),
    [
        ("2025", Year(2025)),
        (" 1970 ", Year(1970)),
        ("9998", Year(9998)),
    ],
)
def test_year_from_key(raw_key: str, expected: Year) -> None:
    assert Year.from_key(raw_key) == expected


@pytest.mark.parametrize("bad_key", [2025, None, True])
def test_year_from_key_invalid_type(bad_key: object) -> None:
    with pytest.raises(TypeError, match="Expected str"):
        Year.from_key(bad_key)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad_key", ["", "   ", "2025a", "-2025", "1969"])
def test_year_from_key_invalid_value(bad_key: str) -> None:
    with pytest.raises(ValueError):
        Year.from_key(bad_key)


@pytest.mark.parametrize(
    ("time_str", "expected"),
    [
        ("2025-01-01 00:00:00", Year(2025)),
        ("2025-06-15 14:30:00", Year(2025)),
        ("2025-12-31 23:59:59", Year(2025)),
        ("2026-01-01 00:00:00", Year(2026)),
    ],
)
def test_year_from_time(time_str: str, expected: Year) -> None:
    t = Time.from_str(time_str)
    assert Year.from_time(t) == expected


def test_year_from_time_invalid_type() -> None:
    with pytest.raises(TypeError, match="Expected Time"):
        Year.from_time("2025-01-01")  # type: ignore[arg-type]


def test_year_time_range() -> None:
    y = Year(2025)
    tr = y.time_range()

    expected = TimeRange(
        begin=Time.from_str("2025-01-01 00:00:00"),
        end=Time.from_str("2026-01-01 00:00:00"),
    )
    assert tr == expected
    assert Time.from_str("2025-01-01 00:00:00") in tr
    assert Time.from_str("2025-12-31 23:59:59") in tr
    assert Time.from_str("2026-01-01 00:00:00") not in tr
