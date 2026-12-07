# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import logging
import queue
import threading
from collections.abc import Callable, Coroutine, Iterator
from typing import Any

import uvloop

from avin.context import Context
from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.asset.asset import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.command.account import AccountCommand
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    OrderCommand,
    PostOrder,
)
from avin.domain.command.position import PositionCommand
from avin.domain.event.account import AccountChanged, AccountEvent
from avin.domain.event.market import BarEvent, MarketEvent
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderEvent,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import PositionEvent
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.timeframe import TimeFrame
from avin.engine.execution import ExecutionEngine
from avin.engine.market_data import MarketDataEngine
from avin.gateway.config import BybitConfig, GatewayConfig
from avin.gateway.factory import GatewayFactory
from avin.gateway.protocol import ExecutionGateway, MarketDataGateway
from avin.tool.terminal.command.chart import ChartCommand, SelectTimeFrame
from avin.tool.terminal.command.indicator import (
    AddIndicator,
    ClearIndicators,
    IndicatorCommand,
    RemoveIndicator,
)
from avin.tool.terminal.command.instrument import (
    InstrumentCommand,
    SelectAsset,
    SelectWatchlist,
)
from avin.tool.terminal.command.session import SelectVenue, SessionCommand
from avin.tool.terminal.event.chart import ChartChanged, ChartEvent
from avin.tool.terminal.event.indicator import IndicatorEvent
from avin.tool.terminal.event.instrument import (
    AssetChanged,
    InstrumentEvent,
    WatchlistChanged,
)
from avin.tool.terminal.event.notify import TerminalError
from avin.tool.terminal.event.session import SessionEvent, VenueChanged

log = logging.getLogger(__name__)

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

        cfg = ctx.wsp.cfg.terminal
        self._active_venue: Venue = cfg.venue
        self._active_tf: TimeFrame = cfg.timeframe
        self._bars_count: int = cfg.bars_count

        self._active_watchlist = self._load_watchlist(cfg.watchlist)
        first_iid = self._active_watchlist[0]

        self._md_gw, self._exec_gw = self._build_gateways(self._active_venue)
        self._md_engine = MarketDataEngine(self._ctx, self._md_gw)
        self._exec_engine = ExecutionEngine(
            self._exec_gw, Account.new(cfg.account, "dbg_tmp_id")
        )

        self._active_asset: AnyAsset = self._md_engine.get_asset(first_iid)
        self._active_chart: Chart = Chart(first_iid, self._active_tf)
        self._active_asset.set_chart(self._active_chart)

        self._out_queue: queue.SimpleQueue[TerminalEvent] = (
            queue.SimpleQueue()
        )
        self._cmd_queue: asyncio.Queue[TerminalCommand] | None = None
        self._gw_queue: asyncio.Queue[GatewayEvent] | None = None

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._running = False
        self._bg_tasks: set[asyncio.Task[Any]] = set()
        self._reader_tasks: list[asyncio.Task[None]] = []

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return

        self._ready.clear()
        self._thread = threading.Thread(
            target=self._thread_entry,
            name="avin-terminal",
            daemon=True,
        )
        self._thread.start()
        self._ready.wait()

    def stop(self) -> None:
        if self._loop is None or self._thread is None:
            return

        self._loop.call_soon_threadsafe(self._request_stop)
        self._thread.join(timeout=5.0)
        self._thread = None
        self._loop = None

    def send(self, cmd: TerminalCommand) -> None:
        if self._loop is None or self._cmd_queue is None:
            raise RuntimeError("Terminal is not running")

        self._loop.call_soon_threadsafe(self._cmd_queue.put_nowait, cmd)

    def drain_events(self) -> Iterator[TerminalEvent]:
        while not self._out_queue.empty():
            yield self._out_queue.get_nowait()

    @property
    def watchlists(self) -> tuple[str, ...]:
        return tuple(self._ctx.service.watchlist.names())

    @property
    def active_venue(self) -> Venue:
        return self._active_venue

    @property
    def active_watchlist(self) -> Watchlist:
        return self._active_watchlist

    @property
    def active_asset(self) -> AnyAsset:
        return self._active_asset

    @property
    def active_timeframe(self) -> TimeFrame:
        return self._active_tf

    @property
    def active_chart(self) -> Chart:
        return self._active_chart

    @property
    def active_account(self) -> Account:
        return self._exec_engine.account

    @property
    def positions(self) -> tuple[Position, ...]:
        return tuple(self._exec_engine.account.positions.values())

    @property
    def orders(self) -> tuple[AnyOrder, ...]:
        return tuple(self._exec_engine.account.orders.values())

    def _thread_entry(self) -> None:
        uvloop.run(self._run())

    async def _run(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._cmd_queue = asyncio.Queue()
        self._gw_queue = asyncio.Queue()
        self._running = True
        self._ready.set()

        try:
            await self._start_session()
            await self._main_loop()
        finally:
            await self._stop_session()
            self._running = False

    def _request_stop(self) -> None:
        self._running = False
        if self._cmd_queue is not None:
            self._cmd_queue.put_nowait(SelectVenue(self._active_venue))

    async def _start_session(self) -> None:
        assert self._gw_queue is not None
        await self._md_gw.connect()
        if self._exec_gw is not self._md_gw:
            await self._exec_gw.connect()

        self._reader_tasks = [
            asyncio.create_task(
                self._read_market(self._md_gw, self._gw_queue),
                name="term-md-reader",
            ),
            asyncio.create_task(
                self._read_execution(self._exec_gw, self._gw_queue),
                name="term-exec-reader",
            ),
        ]

        self._spawn(self._hydrate_account())
        self._spawn(self._activate_chart(self._active_asset, self._active_tf))

    async def _stop_session(self) -> None:
        for task in self._reader_tasks:
            task.cancel()
        for task in self._reader_tasks:
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._reader_tasks.clear()

        for task in list(self._bg_tasks):
            task.cancel()
        for task in list(self._bg_tasks):
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._bg_tasks.clear()

        await self._md_gw.disconnect()
        if self._exec_gw is not self._md_gw:
            await self._exec_gw.disconnect()

    async def _main_loop(self) -> None:
        assert self._cmd_queue is not None
        assert self._gw_queue is not None

        while self._running:
            while not self._cmd_queue.empty():
                if not self._running:
                    return
                self._handle_command(self._cmd_queue.get_nowait())
            self._flush()

            if not self._gw_queue.empty():
                self._handle_gateway_event(self._gw_queue.get_nowait())
                self._flush()
                continue

            cmd_task = asyncio.create_task(self._cmd_queue.get())
            gw_task = asyncio.create_task(self._gw_queue.get())
            done, pending = await asyncio.wait(
                {cmd_task, gw_task},
                return_when=asyncio.FIRST_COMPLETED,
            )
            for task in pending:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await task

            if cmd_task in done:
                if not self._running:
                    return
                self._handle_command(cmd_task.result())
                while not self._cmd_queue.empty():
                    if not self._running:
                        return
                    self._handle_command(self._cmd_queue.get_nowait())

            if gw_task in done:
                self._handle_gateway_event(gw_task.result())

            self._flush()

    def _handle_command(self, cmd: TerminalCommand) -> None:
        match cmd:
            case SelectVenue(venue=venue):
                self._on_select_venue(venue)

            case SelectWatchlist(name=name):
                self._on_select_watchlist(name)

            case SelectAsset(iid=iid):
                self._on_select_asset(iid)

            case SelectTimeFrame(tf=tf):
                self._on_select_timeframe(tf)

            case AddIndicator() | RemoveIndicator() | ClearIndicators():
                pass

            case (
                PostOrder()
                | AmendOrder()
                | CancelOrder()
                | CancelOrders()
                | CancelAllOrders()
            ):
                self._spawn(self._exec_engine.execute(cmd))
                self._spawn(self._exec_engine.execute(cmd))

            case cmd:
                raise NotImplementedError(cmd)

    def _handle_gateway_event(self, event: GatewayEvent) -> None:
        match event:
            case BarEvent():
                self._md_engine.process(event)
                if (
                    event.iid == self._active_asset.iid
                    and event.tf is self._active_tf
                ):
                    self._emit(ChartChanged(self._active_chart))

            case (
                OrderPosted()
                | OrderAmended()
                | OrderFilled()
                | OrderCanceled()
                | OrderRejected()
            ):
                processed = self._exec_engine.process(event)
                if processed is not None:
                    self._emit(processed)

    def _on_select_venue(self, venue: Venue) -> None:
        if venue is self._active_venue:
            return

        self._active_venue = venue
        self._emit(VenueChanged(venue))
        self._spawn(self._switch_venue(venue))

    def _on_select_watchlist(self, name: str) -> None:
        if name == self._active_watchlist.name:
            return

        wl = self._load_watchlist(name)
        self._active_watchlist = wl
        self._emit(WatchlistChanged(wl))

        first_iid = wl[0]
        if first_iid != self._active_asset.iid:
            self._on_select_asset(first_iid)

    def _on_select_asset(self, iid: InstrumentId) -> None:
        if iid == self._active_asset.iid:
            return

        prev_iid = self._active_asset.iid
        prev_tf = self._active_tf
        cmd = UnsubscribeBars(prev_iid, prev_tf)
        self._spawn(self._md_engine.unsubscribe((cmd,)))

        asset = self._md_engine.get_asset(iid)
        chart = Chart(iid, self._active_tf)
        asset.set_chart(chart)

        self._active_asset = asset
        self._active_chart = chart

        self._emit(AssetChanged(asset))
        self._emit(ChartChanged(chart))
        self._spawn(self._activate_chart(asset, self._active_tf))

    def _on_select_timeframe(self, tf: TimeFrame) -> None:
        if tf is self._active_tf:
            return

        iid = self._active_asset.iid
        prev_tf = self._active_tf
        cmd = UnsubscribeBars(iid, prev_tf)
        self._spawn(self._md_engine.unsubscribe((cmd,)))

        chart = Chart(iid, tf)
        self._active_asset.set_chart(chart)

        self._active_tf = tf
        self._active_chart = chart

        self._emit(ChartChanged(chart))
        self._spawn(self._activate_chart(self._active_asset, tf))

    async def _switch_venue(self, venue: Venue) -> None:
        await self._stop_session()
        self._md_gw, self._exec_gw = self._build_gateways(venue)
        self._md_engine = MarketDataEngine(self._ctx, self._md_gw)
        self._exec_engine = ExecutionEngine(
            self._exec_gw, Account.new(str(venue), "dbg_tmp_id")
        )
        await self._start_session()

    async def _hydrate_account(self) -> None:
        await self._exec_engine.sync()
        self._emit(AccountChanged(self._exec_engine.account))
        self._flush()

    async def _activate_chart(self, asset: AnyAsset, tf: TimeFrame) -> None:
        chart = await self._md_engine.load_chart(
            asset.iid, tf, self._bars_count
        )
        if asset.iid == self._active_asset.iid and tf is self._active_tf:
            self._active_chart = chart
            self._emit(ChartChanged(chart))
            self._flush()

        cmd = SubscribeBars(asset.iid, tf)
        await self._md_engine.subscribe((cmd,))

    def _emit(self, event: TerminalEvent) -> None:
        self._out_queue.put_nowait(event)

    def _flush(self) -> None:
        if not self._out_queue.empty():
            self._notify_cb()

    def _spawn(self, coro: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(self._run_safe(coro))
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)

    async def _run_safe(self, coro: Coroutine[Any, Any, None]) -> None:
        try:
            await coro
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            msg = "Terminal background task failed"
            log.exception(f"{msg}: {exc}")
            self._emit(TerminalError(str(exc), msg))
            self._flush()

    def _load_watchlist(self, name: str) -> Watchlist:
        wl = self._ctx.service.watchlist.load(name)
        if wl.is_empty:
            raise ValueError(f"Watchlist '{name}' is empty")

        return wl

    def _build_gateways(
        self, venue: Venue
    ) -> tuple[MarketDataGateway, ExecutionGateway]:
        cfg = self._gateway_config(venue)
        md_gw = GatewayFactory.market_data(cfg)
        exec_gw = GatewayFactory.execution(cfg)
        return md_gw, exec_gw

    def _gateway_config(self, venue: Venue) -> GatewayConfig:
        secret = self._ctx.wsp.secret
        match venue:
            case Venue.BYBIT:
                return BybitConfig(
                    api_key=secret.bybit_api_key,
                    api_secret=secret.bybit_api_secret,
                )

            case _:
                raise ValueError(f"Unsupported venue: {venue}")

    @staticmethod
    async def _read_market(
        gw: MarketDataGateway,
        out: asyncio.Queue[GatewayEvent],
    ) -> None:
        async for event in gw.market_events():
            out.put_nowait(event)

    @staticmethod
    async def _read_execution(
        gw: ExecutionGateway,
        out: asyncio.Queue[GatewayEvent],
    ) -> None:
        async for event in gw.execution_events():
            out.put_nowait(event)
