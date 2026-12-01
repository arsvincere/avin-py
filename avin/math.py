# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import math


def round_sig(value: float, sig: int = 3) -> float:
    if value == 0.0:
        return 0.0
    digits = sig - 1 - math.floor(math.log10(abs(value)))

    return round(value, digits)
