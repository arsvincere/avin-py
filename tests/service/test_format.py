# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.service.format import (
    format_int,
    format_size,
    format_table,
    format_years,
    truncate,
)


@pytest.mark.parametrize(
    ("text", "max_len", "expected"),
    [
        ("BTCUSDT", 32, "BTCUSDT"),
        ("12345", 5, "12345"),
        ("123456", 5, "12..."),
        ("Sberbank of Russia", 10, "Sberban..."),
    ],
)
def test_truncate(text: str, max_len: int, expected: str) -> None:
    assert truncate(text, max_len=max_len) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "0"),
        (42, "42"),
        (999, "999"),
        (1000, "1 000"),
        (1405, "1 405"),
        (1234567, "1 234 567"),
        (-2500, "-2 500"),
    ],
)
def test_format_int(value: int, expected: str) -> None:
    assert format_int(value) == expected


@pytest.mark.parametrize(
    ("num_bytes", "expected"),
    [
        (0, "0 B"),
        (512, "512 B"),
        (1023, "1023 B"),
        (1024, "1.0 KB"),
        (1536, "1.5 KB"),
        (1024 * 1024, "1.0 MB"),
        (1024**3, "1.0 GB"),
        (1024**4, "1.0 TB"),
        (2 * 1024**5, "2048.0 TB"),
    ],
)
def test_format_size(num_bytes: int, expected: str) -> None:
    assert format_size(num_bytes) == expected


def test_format_table_without_summary() -> None:
    result = format_table(
        headers=("Exchange", "Count"),
        rows=[("Bybit", "10"), ("MOEX", "250")],
        alignments=("left", "right"),
    )
    expected = "\n".join(
        [
            "┌──────────┬───────┐",
            "│ Exchange │ Count │",
            "├──────────┼───────┤",
            "│ Bybit    │    10 │",
            "│ MOEX     │   250 │",
            "└──────────┴───────┘",
        ]
    )
    assert result == expected


def test_format_table_default_left_alignment() -> None:
    result = format_table(
        headers=("ColA", "ColB"),
        rows=[("1", "22")],
    )
    expected = "\n".join(
        [
            "┌──────┬──────┐",
            "│ ColA │ ColB │",
            "├──────┼──────┤",
            "│ 1    │ 22   │",
            "└──────┴──────┘",
        ]
    )
    assert result == expected


def test_format_table_with_summary() -> None:
    result = format_table(
        headers=("Exchange", "Category", "Instruments"),
        rows=[
            ("Bybit", "Crypto", "499"),
            ("Bybit", "Perpetual", "906"),
        ],
        alignments=("left", "left", "right"),
        summary=("Total cached:", "1 405"),
    )
    expected = "\n".join(
        [
            "┌──────────┬───────────┬─────────────┐",
            "│ Exchange │ Category  │ Instruments │",
            "├──────────┼───────────┼─────────────┤",
            "│ Bybit    │ Crypto    │         499 │",
            "│ Bybit    │ Perpetual │         906 │",
            "├──────────┴───────────┴─────────────┤",
            "│ Total cached:                1 405 │",
            "└────────────────────────────────────┘",
        ]
    )
    assert result == expected


@pytest.mark.parametrize(
    ("years", "expected"),
    [
        ([2025], "2025"),
        ([2023, 2024, 2025], "2023-2025"),
        ([2020, 2022, 2023, 2024, 2026], "2020, 2022-2024, 2026"),
        ([2025, 2024, 2025], "2024-2025"),
    ],
)
def test_format_years(years: list[int], expected: str) -> None:
    assert format_years(years) == expected


def test_format_table_expands_width_for_long_summary() -> None:
    result = format_table(
        headers=("A", "B"),
        rows=[("1", "2")],
        summary=("Very long summary label:", "100 000 files"),
    )
    lines = result.splitlines()
    assert len(lines[0]) == len(lines[-1])
    assert "Very long summary label:" in lines[-2]
    assert "100 000 files" in lines[-2]
