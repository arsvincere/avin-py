# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class TradeKind(enum.IntEnum):
    LONG = 1
    SHORT = -1

    def __str__(self) -> str:
        return "Long" if self is TradeKind.LONG else "Short"
