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

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.asset.asset import AnyAsset
from avin.domain.command.any import AnyCommand
from avin.domain.command.indicator import (
    AddIndicator,
    ClearIndicators,
    RemoveIndicator,
)
from avin.domain.command.session import SelectVenue
from avin.domain.event.account import (
    AccountChanged,
    AccountSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
)
from avin.domain.event.any import AnyEvent
from avin.domain.event.chart import (
    ChartBackFilled,
    ChartChanged,
    ChartEvent,
    ChartNewBar,
    ChartUpdBar,
)
from avin.domain.event.indicator import IndicatorAdded, IndicatorRemoved
from avin.domain.event.instrument import AssetChanged, WatchlistChanged
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.domain.event.session import VenueChanged
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.gateway.config import BybitConfig, GatewayConfig
from avin.gateway.factory import GatewayFactory
from avin.gateway.protocol import Gateway
from avin.runtime.engine.data import DataEngine
from avin.runtime.engine.exec import ExecEngine
from avin.runtime.state.facade import State
from avin.sdk.context import Context
from avin.sdk.terminal.session import TerminalSessionManager
from avin.system.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData

log = logging.getLogger(__name__)

_MAX_CACHED_ASSETS = 2000

_DIRECT_EVENTS: tuple[type[Any], ...] = (
    AccountChanged,
    AccountSynced,
    BalancesSynced,
    OrdersSynced,
    PositionsSynced,
    IndicatorAdded,
    IndicatorRemoved,
    WatchlistChanged,
    AssetChanged,
    OrderPosted,
    OrderAmended,
    OrderFilled,
    OrderCanceled,
    OrderRejected,
    PositionOpened,
    PositionUpdated,
    PositionClosed,
    VenueChanged,
)


class Terminal:
    def __init__(
        self,
        ctx: Context,
        data: TerminalSessionData | None = None,
    ) -> None:
        self._ctx = ctx
        self._notify_cb: Callable[[], None] | None = None

        if data is None:
            data = TerminalSessionManager.default()

        self._bus = Bus()
        self._gw: Gateway | None = (
            self._build_gateway(data.venue)
            if data.venue is not None
            else None
        )
        self._state = State(
            max_assets=_MAX_CACHED_ASSETS,
            account=(
                Account.new(data.account, "dbg_tmp_id")
                if data.account is not None
                else None
            ),
            on_asset_evict=self._on_asset_evict,
        )
        self._data_engine = DataEngine(
            ctx=self._ctx,
            bus=self._bus,
            state=self._state,
            spawn=self._spawn,
            gateway=self._gw,
        )
        self._exec_engine = ExecEngine(
            bus=self._bus,
            state=self._state,
            spawn=self._spawn,
            gateway=self._gw,
        )
        self._session = TerminalSession.build(
            data=data,
            ctx=self._ctx,
            bus=self._bus,
            state=self._state,
            data_engine=self._data_engine,
            spawn=self._spawn,
            flush=self._flush,
        )
        self._register_bus()

        self._out_queue: queue.SimpleQueue[AnyEvent] = queue.SimpleQueue()
        self._cmd_queue: asyncio.Queue[AnyCommand] | None = None
        self._gw_queue: asyncio.Queue[AnyEvent] | None = None

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._thread_ident: int | None = None
        self._ready = threading.Event()
        self._running = False
        self._bg_tasks: set[asyncio.Task[Any]] = set()

    @property
    def bus(self) -> Bus:
        return self._bus

    @property
    def state(self) -> State:
        return self._state

    @property
    def session(self) -> TerminalSession:
        return self._session

    @property
    def watchlists(self) -> tuple[str, ...]:
        return tuple(self._ctx.service.watchlist.names())

    def start(self, notify_cb: Callable[[], None]) -> None:
        if self._thread is not None and self._thread.is_alive():
            return

        self._notify_cb = notify_cb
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
        self._thread_ident = None
        self._loop = None
        self._notify_cb = None

    def send_command(self, cmd: AnyCommand) -> None:
        if self._loop is None or self._cmd_queue is None:
            raise RuntimeError("Terminal is not running")

        if threading.get_ident() == self._thread_ident:
            self._cmd_queue.put_nowait(cmd)
        else:
            self._loop.call_soon_threadsafe(self._cmd_queue.put_nowait, cmd)

    def send_event(self, event: AnyEvent) -> None:
        if self._loop is None or self._gw_queue is None:
            return

        if threading.get_ident() == self._thread_ident:
            self._gw_queue.put_nowait(event)
        else:
            self._loop.call_soon_threadsafe(self._gw_queue.put_nowait, event)

    def drain_events(self) -> Iterator[AnyEvent]:
        while not self._out_queue.empty():
            yield self._out_queue.get_nowait()

    def _register_bus(self) -> None:
        self._bus.register(SelectVenue, self._on_select_venue)

        self._bus.register(AddIndicator, self._on_indicator_cmd)
        self._bus.register(RemoveIndicator, self._on_indicator_cmd)
        self._bus.register(ClearIndicators, self._on_indicator_cmd)

        for event_type in _DIRECT_EVENTS:
            self._bus.subscribe(event_type, self._emit)

        self._bus.subscribe(ChartChanged, self._on_chart_event)
        self._bus.subscribe(ChartNewBar, self._on_chart_event)
        self._bus.subscribe(ChartUpdBar, self._on_chart_event)
        self._bus.subscribe(ChartBackFilled, self._on_chart_event)

    def _on_asset_evict(self, iid: InstrumentId, asset: AnyAsset) -> None:
        self._data_engine.on_asset_evicted(iid, asset)

    def _thread_entry(self) -> None:
        self._thread_ident = threading.get_ident()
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
            self._cmd_queue.put_nowait(SelectVenue(Venue.BYBIT))

    async def _start_session(self) -> None:
        if self._gw is not None:
            await self._gw.connect()
            if self._state.account.current is not None:
                self._spawn(self._exec_engine.sync())

        self._session.activate_current()

    async def _stop_session(self) -> None:
        for task in list(self._bg_tasks):
            task.cancel()
        for task in list(self._bg_tasks):
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._bg_tasks.clear()

        if self._gw is not None:
            await self._gw.disconnect()

    async def _main_loop(self) -> None:
        assert self._cmd_queue is not None
        assert self._gw_queue is not None

        while self._running:
            while not self._cmd_queue.empty():
                # TODO: что блять за вечный цикл?????
                # какого хрена мы вообще попали в _main_loop в незапущенном
                # состоянии??
                if not self._running:
                    return
                self._bus.send(self._cmd_queue.get_nowait())
            self._flush()

            if not self._gw_queue.empty():
                self._bus.send(self._gw_queue.get_nowait())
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
                self._bus.send(cmd_task.result())
                while not self._cmd_queue.empty():
                    if not self._running:
                        return
                    self._bus.send(self._cmd_queue.get_nowait())

            if gw_task in done:
                self._bus.send(gw_task.result())

            self._flush()

    def _on_select_venue(self, cmd: SelectVenue) -> None:
        if cmd.venue is self._session.venue:
            return

        self._bus.publish(VenueChanged(cmd.venue))
        self._spawn(self._switch_venue(cmd.venue))

    def _on_indicator_cmd(self, _cmd: AnyCommand) -> None:
        raise NotImplementedError()

    def _on_chart_event(self, event: ChartEvent) -> None:
        if self._session.is_active_chart_event(event):
            self._emit(event)

    async def _switch_venue(self, venue: Venue) -> None:
        await self._stop_session()
        self._data_engine.reset()
        self._exec_engine.reset()
        self._state.clear()
        self._state.account.set(None)

        self._gw = self._build_gateway(venue)
        self._data_engine.set_gateway(self._gw)
        self._exec_engine.set_gateway(self._gw)

        await self._start_session()

    def _emit(self, event: AnyEvent) -> None:
        self._out_queue.put_nowait(event)

    def _flush(self) -> None:
        if not self._out_queue.empty() and self._notify_cb is not None:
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
            log.exception(f"Terminal background task failed: {exc}")
            self._flush()

    def _build_gateway(self, venue: Venue) -> Gateway:
        cfg = self._gateway_config(venue)
        return GatewayFactory.create(cfg, sink=self)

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
