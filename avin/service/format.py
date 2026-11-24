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

    def rule(cross: str) -> str:
        return cross.join("─" * (w + 2) for w in widths)

    def fmt_row(row: Sequence[str]) -> str:
        cells: list[str] = []
        for i, cell in enumerate(row):
            w = widths[i]
            padded = (
                f"{cell:>{w}}" if aligns[i] == "right" else f"{cell:<{w}}"
            )
            cells.append(f" {padded} ")
        return "│".join(cells)

    top = rule("┬")
    mid = rule("┼")
    bot = rule("┴")

    lines = [top, fmt_row(headers), mid]
    lines.extend(fmt_row(row) for row in rows)
    lines.append(bot)

    if summary is not None:
        label, val = summary
        total_width = len(bot)
        gap = max(1, total_width - len(label) - len(val) - 2)
        lines.append(f" {label}{' ' * gap}{val} ")
        lines.append("─" * total_width)

    return "\n".join(lines)
