# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class BarKind(enum.Enum):
    BEAR = -1
    NEUTRAL = 0
    BULL = 1

    def __str__(self) -> str:
        return self.name.title()
