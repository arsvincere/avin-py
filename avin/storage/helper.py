# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path


def prune_empty_dirs(start_dir: Path, stop_at: Path) -> None:
    current = start_dir
    while current != stop_at and current.is_relative_to(stop_at):
        if not current.exists():
            current = current.parent
            continue
        if any(current.iterdir()):
            break
        current.rmdir()
        current = current.parent
