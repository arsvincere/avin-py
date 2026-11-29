# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year


def test_creation_and_str() -> None:
    t1 = Time.from_str("2026-01-01 10:00")
    t2 = Time.from_str("2026-01-01 11:00")
    tr = TimeRange(t1, t2)

    assert tr.begin == t1
    assert tr.end == t2
    assert str(tr) == "[2026-01-01 10:00, 2026-01-01 11:00)"
    assert not tr.is_empty()


def test_empty_range() -> None:
    t = Time.from_str("2026-01-01 10:00")
    tr = TimeRange(t, t)

    assert tr.is_empty()
    assert str(tr) == "[2026-01-01 10:00, 2026-01-01 10:00)"
    # Полуинтервал [t, t) не содержит даже саму граничную точку t
    assert (t in tr) is False


def test_contains_half_open_boundaries() -> None:
    before = Time.from_str("2026-01-01 09:59:59")
    begin = Time.from_str("2026-01-01 10:00")
    middle = Time.from_str("2026-01-01 10:30")
    end = Time.from_str("2026-01-01 11:00")
    after = Time.from_str("2026-01-01 11:00:01")

    tr = TimeRange(begin, end)

    assert (before in tr) is False
    assert (begin in tr) is True  # левая граница включена
    assert (middle in tr) is True
    assert (end in tr) is False  # правая граница исключена
    assert (after in tr) is False


def test_adjacent_ranges_do_not_overlap_on_boundary() -> None:
    t0 = Time.from_str("2026-01-01 10:00")
    t1 = Time.from_str("2026-01-01 10:05")
    t2 = Time.from_str("2026-01-01 10:10")

    bar1 = TimeRange(t0, t1)
    bar2 = TimeRange(t1, t2)

    assert t1 not in bar1
    assert t1 in bar2


@pytest.mark.parametrize(
    ("begin", "end", "expected"),
    [
        (
            Time.from_str("2026-01-01"),
            Time.from_str("2026-01-01"),
            [],
        ),
        (
            Time.from_str("2026-03-10"),
            Time.from_str("2026-05-01"),
            [Year(2026)],
        ),
        (
            Time.from_str("2025-01-01"),
            Time.from_str("2026-01-01"),
            [Year(2025)],
        ),
        (
            Time.from_str("2025-12-31 23:59:59"),
            Time.from_str("2026-01-01 00:00:01"),
            [Year(2025), Year(2026)],
        ),
        (
            Time.from_str("2023-06-15"),
            Time.from_str("2026-02-01"),
            [Year(2023), Year(2024), Year(2025), Year(2026)],
        ),
    ],
)
def test_to_years(begin: Time, end: Time, expected: list[Year]) -> None:
    assert TimeRange(begin, end).to_years() == expected


def test_equality_hashing_and_immutability() -> None:
    t1 = Time(1_000)
    t2 = Time(2_000)
    tr1 = TimeRange(t1, t2)
    tr2 = TimeRange(Time(1_000), Time(2_000))
    tr3 = TimeRange(t1, Time(3_000))

    assert tr1 == tr2
    assert tr1 != tr3
    assert hash(tr1) == hash(tr2)
    assert len({tr1, tr2, tr3}) == 2

    with pytest.raises(FrozenInstanceError):
        tr1.begin = Time(0)  # type: ignore[misc]


def test_begin_greater_than_end_raises_value_error() -> None:
    t1 = Time.from_str("2026-01-01 12:00")
    t2 = Time.from_str("2026-01-01 10:00")

    with pytest.raises(ValueError, match="TimeRange begin > end"):
        TimeRange(t1, t2)


@pytest.mark.parametrize(
    ("begin", "end", "expected_msg"),
    [
        ("2026-01-01", Time(100), "Expected Time, got str"),
        (100, Time(200), "Expected Time, got int"),
        (None, Time(200), "Expected Time, got NoneType"),
        (Time(100), "2026-01-02", "Expected Time, got str"),
        (Time(100), 200, "Expected Time, got int"),
        (Time(100), None, "Expected Time, got NoneType"),
    ],
)
def test_init_invalid_types_raise_type_error(
    begin: object, end: object, expected_msg: str
) -> None:
    with pytest.raises(TypeError, match=expected_msg):
        TimeRange(begin, end)  # type: ignore[arg-type]


@pytest.mark.parametrize("invalid_item", [None, 1_000, "2026-01-01 10:30"])
def test_contains_invalid_type_raises_type_error(
    invalid_item: object,
) -> None:
    tr = TimeRange(Time(0), Time(2_000))
    expected_type = type(invalid_item).__name__

    with pytest.raises(
        TypeError, match=f"Expected Time, got {expected_type}"
    ):
        _ = invalid_item in tr  # type: ignore[operator]


def test_is_single_year() -> None:
    t = Time.from_str("2026-01-01")
    assert TimeRange(t, t).is_single_year() is True

    same_year = TimeRange(
        Time.from_str("2026-01-01"), Time.from_str("2027-01-01")
    )
    assert same_year.is_single_year() is True

    multi_year = TimeRange(
        Time.from_str("2025-12-31"), Time.from_str("2026-01-02")
    )
    assert multi_year.is_single_year() is False


def test_intersect_and_operator() -> None:
    a = TimeRange(Time.from_str("2026-01-01"), Time.from_str("2026-01-10"))
    b = TimeRange(Time.from_str("2026-01-05"), Time.from_str("2026-01-15"))
    c = TimeRange(Time.from_str("2026-01-10"), Time.from_str("2026-01-20"))

    expected = TimeRange(
        Time.from_str("2026-01-05"), Time.from_str("2026-01-10")
    )
    assert a.intersect(b) == expected
    assert (a & b) == expected
    assert a.intersect(c) is None
    assert (a & c) is None

    with pytest.raises(TypeError, match="Expected TimeRange"):
        a.intersect("not_range")  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        _ = a & "not_range"  # type: ignore[operator]


def test_union_and_operator() -> None:
    a = TimeRange(Time.from_str("2026-01-01"), Time.from_str("2026-01-10"))
    b = TimeRange(Time.from_str("2026-01-10"), Time.from_str("2026-01-15"))
    c = TimeRange(Time.from_str("2026-01-20"), Time.from_str("2026-01-25"))
    empty = TimeRange(
        Time.from_str("2026-01-05"), Time.from_str("2026-01-05")
    )

    expected = TimeRange(
        Time.from_str("2026-01-01"), Time.from_str("2026-01-15")
    )
    assert a.union(b) == expected
    assert (a | b) == expected
    assert a.union(c) is None
    assert (a | c) is None
    assert a.union(empty) is None

    with pytest.raises(TypeError, match="Expected TimeRange"):
        a.union("not_range")  # type: ignore[arg-type]

    with pytest.raises(TypeError):
        _ = a | "not_range"  # type: ignore[operator]


def test_split_by_years() -> None:
    empty = TimeRange(
        Time.from_str("2026-01-01"), Time.from_str("2026-01-01")
    )
    assert empty.split_by_years() == []

    tr = TimeRange(Time.from_str("2024-06-15"), Time.from_str("2026-03-10"))
    assert tr.split_by_years() == [
        TimeRange(Time.from_str("2024-06-15"), Time.from_str("2025-01-01")),
        TimeRange(Time.from_str("2025-01-01"), Time.from_str("2026-01-01")),
        TimeRange(Time.from_str("2026-01-01"), Time.from_str("2026-03-10")),
    ]


def test_from_year_and_from_years() -> None:
    y2025 = Year(2025)
    y2026 = Year(2026)

    assert TimeRange.from_year(y2025) == TimeRange(
        Time.from_str("2025-01-01"), Time.from_str("2026-01-01")
    )
    assert TimeRange.from_years(y2025, y2026) == TimeRange(
        Time.from_str("2025-01-01"), Time.from_str("2027-01-01")
    )

    with pytest.raises(TypeError, match="Expected Year"):
        TimeRange.from_year(2025)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Year"):
        TimeRange.from_years(2025, y2026)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected Year"):
        TimeRange.from_years(y2025, 2026)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Begin year > end year"):
        TimeRange.from_years(y2026, y2025)
