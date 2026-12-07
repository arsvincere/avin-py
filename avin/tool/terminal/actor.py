# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import queue
from collections.abc import Callable, Iterator

from avin.context import Context
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.asset.asset import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.command.account import AccountCommand
from avin.domain.command.order import OrderCommand
from avin.domain.command.position import PositionCommand
from avin.domain.event.account import AccountEvent
from avin.domain.event.market import MarketEvent
from avin.domain.event.order import OrderEvent
from avin.domain.event.position import PositionEvent
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.timeframe import TimeFrame
from avin.tool.terminal.command.chart import ChartCommand
from avin.tool.terminal.command.indicator import IndicatorCommand
from avin.tool.terminal.command.instrument import InstrumentCommand
from avin.tool.terminal.command.session import SessionCommand
from avin.tool.terminal.event.chart import ChartEvent
from avin.tool.terminal.event.indicator import IndicatorEvent
from avin.tool.terminal.event.instrument import InstrumentEvent
from avin.tool.terminal.event.notify import TerminalError
from avin.tool.terminal.event.session import SessionEvent

type TerminalCommand = (
    SessionCommand
    | InstrumentCommand
    | ChartCommand
    | IndicatorCommand
    | AccountCommand
    | OrderCommand
    | PositionCommand
)

type TerminalEvent = (
    SessionEvent
    | InstrumentEvent
    | ChartEvent
    | IndicatorEvent
    | AccountEvent
    | OrderEvent
    | PositionEvent
    | TerminalError
)

type GatewayEvent = MarketEvent | OrderEvent


class Terminal:
    def __init__(self, ctx: Context, notify_cb: Callable[[], None]) -> None:
        self._ctx = ctx
        self._notify_cb = notify_cb
        self._gw_queue: queue.SimpleQueue[GatewayEvent] = queue.SimpleQueue()
        self._cmd_queue: queue.SimpleQueue[TerminalCommand] = (
            queue.SimpleQueue()
        )
        self._out_queue: queue.SimpleQueue[TerminalEvent] = (
            queue.SimpleQueue()
        )
        ...

    def start(self) -> None: ...

    def stop(self) -> None: ...

    def send(self, cmd: TerminalCommand) -> None: ...

    def drain_events(self) -> Iterator[TerminalEvent]:
        while not self._out_queue.empty():
            yield self._out_queue.get_nowait()

    @property
    def watchlists(self) -> tuple[str, ...]: ...

    @property
    def active_venue(self) -> Venue: ...

    @property
    def active_watchlist(self) -> Watchlist: ...

    @property
    def active_asset(self) -> AnyAsset: ...

    @property
    def active_timeframe(self) -> TimeFrame: ...

    @property
    def active_chart(self) -> Chart: ...

    @property
    def active_account(self) -> Account: ...

    @property
    def positions(self) -> tuple[Position, ...]: ...

    @property
    def orders(self) -> tuple[AnyOrder, ...]: ...
