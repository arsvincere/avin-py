# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.event.bar import BarEvent
from avin.domain.event.order import (
    OrderEvent,
)

type MarketEvent = BarEvent
type AnyEvent = MarketEvent | OrderEvent
