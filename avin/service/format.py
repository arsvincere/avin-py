# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

Align = Literal["left", "right"]

_MAX_NAME_LEN = 32


def truncate(text: str, max_len: int = _MAX_NAME_LEN) -> str:
    if len(text) <= max_len:
        return text
    return f"{text[: max_len - 3]}..."


def format_int(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def format_size(num_bytes: int) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    size = float(num_bytes)
    for unit in units:
        if size < 1024.0 or unit == units[-1]:
            if unit == "B":
                return f"{int(size)} B"
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{num_bytes} B"


def format_years(years: list[int]) -> str:
    ordered = sorted(set(years))
    ranges: list[str] = []
    start = prev = ordered[0]

    for y in ordered[1:]:
        if y == prev + 1:
            prev = y
        else:
            ranges.append(f"{start}" if start == prev else f"{start}-{prev}")
            start = prev = y

    ranges.append(f"{start}" if start == prev else f"{start}-{prev}")

    return ", ".join(ranges)


def format_table(
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    alignments: Sequence[Align] | None = None,
    summary: tuple[str, str] | None = None,
) -> str:
    cols = len(headers)
    aligns: list[Align] = (
        list(alignments) if alignments is not None else ["left"] * cols
    )

    all_rows: list[Sequence[str]] = [headers, *rows]
    widths = [max(len(row[i]) for row in all_rows) for i in range(cols)]

    if summary is not None and cols > 0:
        label, val = summary
        min_inner = len(label) + len(val) + 3
        cur_inner = sum(w + 2 for w in widths) + (cols - 1)
        if min_inner > cur_inner:
            widths[-1] += min_inner - cur_inner

    def rule(left: str, cross: str, right: str) -> str:
        inner = cross.join("─" * (w + 2) for w in widths)
        return f"{left}{inner}{right}"

    def fmt_row(row: Sequence[str]) -> str:
        cells: list[str] = []
        for i, cell in enumerate(row):
            w = widths[i]
            padded = (
                f"{cell:>{w}}" if aligns[i] == "right" else f"{cell:<{w}}"
            )
            cells.append(f" {padded} ")
        return f"│{'│'.join(cells)}│"

    top = rule("┌", "┬", "┐")
    mid = rule("├", "┼", "┤")

    lines = [top, fmt_row(headers), mid]
    lines.extend(fmt_row(row) for row in rows)

    if summary is not None:
        lines.append(rule("├", "┴", "┤"))
        label, val = summary
        inner_width = len(top) - 2
        gap = max(1, inner_width - len(label) - len(val) - 2)
        lines.append(f"│ {label}{' ' * gap}{val} │")
        lines.append(f"└{'─' * inner_width}┘")
    else:
        lines.append(rule("└", "┴", "┘"))

    return "\n".join(lines)
