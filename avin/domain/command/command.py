# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.command.market import (
    BarCommand,
)
from avin.domain.command.order import (
    OrderCommand,
)

type AnyCommand = BarCommand | OrderCommand
