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
from avin.domain.account.position import Position
from avin.domain.asset.asset import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.command.any import AnyCommand
from avin.domain.command.chart import SelectTimeFrame
from avin.domain.command.indicator import (
    AddIndicator,
    ClearIndicators,
    RemoveIndicator,
)
from avin.domain.command.instrument import (
    SelectAsset,
    SelectWatchlist,
)
from avin.domain.command.market import SubscribeBars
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
from avin.domain.instrument.watchlist import Watchlist
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.config import BybitConfig, GatewayConfig
from avin.gateway.factory import GatewayFactory
from avin.gateway.protocol import Gateway
from avin.runtime.context import Context
from avin.runtime.engine.data import DataEngine
from avin.runtime.engine.exec import ExecEngine
from avin.runtime.state.facade import State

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
    def __init__(self, ctx: Context) -> None:
        self._ctx = ctx
        self._notify_cb: Callable[[], None] | None = None

        cfg = ctx.wsp.cfg.terminal
        self._active_venue: Venue = cfg.venue
        self._active_tf: TimeFrame = cfg.timeframe
        self._bars_count: int = cfg.bars_count

        self._active_watchlist: Watchlist | None = self._try_load_watchlist(
            cfg.watchlist
        )
        self._active_iid: InstrumentId | None = (
            self._active_watchlist[0]
            if self._active_watchlist is not None
            and not self._active_watchlist.is_empty
            else None
        )

        self._bus = Bus()
        self._gw: Gateway = self._build_gateway(self._active_venue)
        self._state = State(
            max_assets=_MAX_CACHED_ASSETS,
            account=Account.new(cfg.account, "dbg_tmp_id"),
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
        self._register_bus()

        if self._active_iid is not None:
            self._data_engine.get_asset(self._active_iid)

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
    def watchlists(self) -> tuple[str, ...]:
        return tuple(self._ctx.service.watchlist.names())

    @property
    def active_venue(self) -> Venue:
        return self._active_venue

    @property
    def active_watchlist(self) -> Watchlist | None:
        return self._active_watchlist

    @property
    def active_asset(self) -> AnyAsset | None:
        if self._active_iid is None:
            return None

        return self._state.asset.get(self._active_iid)

    @property
    def active_timeframe(self) -> TimeFrame:
        return self._active_tf

    @property
    def active_chart(self) -> Chart | None:
        if self._active_iid is None:
            return None

        return self._state.asset.chart(self._active_iid, self._active_tf)

    @property
    def active_account(self) -> Account | None:
        return self._state.account.current

    @property
    def positions(self) -> tuple[Position, ...]:
        return self._state.account.positions()

    @property
    def orders(self) -> tuple[AnyOrder, ...]:
        return self._state.account.orders()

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
        self._bus.register(SelectWatchlist, self._on_select_watchlist)
        self._bus.register(SelectAsset, self._on_select_asset)
        self._bus.register(SelectTimeFrame, self._on_select_timeframe)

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
            self._cmd_queue.put_nowait(SelectVenue(self._active_venue))

    async def _start_session(self) -> None:
        await self._gw.connect()
        self._spawn(self._exec_engine.sync())
        if self._active_iid is not None:
            self._spawn(
                self._activate_chart(self._active_iid, self._active_tf)
            )

    async def _stop_session(self) -> None:
        for task in list(self._bg_tasks):
            task.cancel()
        for task in list(self._bg_tasks):
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._bg_tasks.clear()

        await self._gw.disconnect()

    async def _main_loop(self) -> None:
        assert self._cmd_queue is not None
        assert self._gw_queue is not None

        while self._running:
            while not self._cmd_queue.empty():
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
        if cmd.venue is self._active_venue:
            return

        self._active_venue = cmd.venue
        self._bus.publish(VenueChanged(cmd.venue))
        self._spawn(self._switch_venue(cmd.venue))

    def _on_select_watchlist(self, cmd: SelectWatchlist) -> None:
        if (
            self._active_watchlist is not None
            and cmd.name == self._active_watchlist.name
        ):
            return

        wl = self._ctx.service.watchlist.load(cmd.name)
        self._active_watchlist = wl
        self._bus.publish(WatchlistChanged(wl))

        if wl.is_empty:
            self._active_iid = None
            return

        first_iid = wl[0]
        if first_iid != self._active_iid:
            self._on_select_asset(SelectAsset(first_iid))

    def _on_select_asset(self, cmd: SelectAsset) -> None:
        if cmd.iid == self._active_iid:
            return

        self._active_iid = cmd.iid
        asset = self._data_engine.get_asset(cmd.iid)
        self._bus.publish(AssetChanged(asset))

        existing = self._state.asset.chart(cmd.iid, self._active_tf)
        if existing is not None:
            self._bus.publish(ChartChanged(existing))
            return

        self._spawn(self._activate_chart(cmd.iid, self._active_tf))

    def _on_select_timeframe(self, cmd: SelectTimeFrame) -> None:
        if cmd.tf is self._active_tf:
            return

        self._active_tf = cmd.tf
        if self._active_iid is None:
            return

        existing = self._state.asset.chart(self._active_iid, cmd.tf)
        if existing is not None:
            self._bus.publish(ChartChanged(existing))
            return

        self._spawn(self._activate_chart(self._active_iid, cmd.tf))

    def _on_indicator_cmd(self, _cmd: AnyCommand) -> None:
        raise NotImplementedError()

    def _on_chart_event(self, event: ChartEvent) -> None:
        chart = event.chart
        if chart.iid == self._active_iid and chart.tf is self._active_tf:
            self._emit(event)

    async def _switch_venue(self, venue: Venue) -> None:
        await self._stop_session()
        self._data_engine.reset()
        self._exec_engine.reset()
        self._state.clear()
        self._state.account.set(Account.new(str(venue), "dbg_tmp_id"))

        self._gw = self._build_gateway(venue)
        self._data_engine.set_gateway(self._gw)
        self._exec_engine.set_gateway(self._gw)

        if self._active_iid is not None:
            self._data_engine.get_asset(self._active_iid)

        await self._start_session()

    async def _activate_chart(self, iid: InstrumentId, tf: TimeFrame) -> None:
        chart = await self._data_engine.load_chart(iid, tf, self._bars_count)
        if iid == self._active_iid and tf is self._active_tf:
            self._bus.publish(ChartChanged(chart))
            self._flush()

        await self._data_engine.subscribe((SubscribeBars(iid, tf),))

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

    def _try_load_watchlist(self, name: str) -> Watchlist | None:
        if not name or not self._ctx.service.watchlist.is_exist(name):
            return None

        return self._ctx.service.watchlist.load(name)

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
