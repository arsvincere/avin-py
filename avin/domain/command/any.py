# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.command.account import AccountCommand
from avin.domain.command.chart import ChartCommand
from avin.domain.command.indicator import IndicatorCommand
from avin.domain.command.instrument import InstrumentCommand
from avin.domain.command.market import MarketCommand
from avin.domain.command.order import OrderCommand
from avin.domain.command.position import PositionCommand
from avin.domain.command.session import SessionCommand

type AnyCommand = (
    AccountCommand
    | ChartCommand
    | IndicatorCommand
    | InstrumentCommand
    | MarketCommand
    | OrderCommand
    | PositionCommand
    | SessionCommand
)
