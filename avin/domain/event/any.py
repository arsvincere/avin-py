# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.event.account import AccountEvent
from avin.domain.event.chart import ChartEvent
from avin.domain.event.indicator import IndicatorEvent
from avin.domain.event.instrument import InstrumentEvent
from avin.domain.event.market import MarketEvent
from avin.domain.event.order import OrderEvent
from avin.domain.event.position import PositionEvent
from avin.domain.event.session import SessionEvent

type AnyEvent = (
    AccountEvent
    | ChartEvent
    | IndicatorEvent
    | InstrumentEvent
    | MarketEvent
    | OrderEvent
    | PositionEvent
    | SessionEvent
)
