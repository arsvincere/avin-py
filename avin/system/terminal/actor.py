# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import threading
from collections.abc import Callable

import uvloop

from avin.core.bus import Bus
from avin.domain.account.account import Account
from avin.domain.command.any import AnyCommand
from avin.domain.command.indicator import (
    AddIndicator,
    ClearIndicators,
    RemoveIndicator,
)
from avin.runtime.context import Context
from avin.runtime.kernel import Kernel
from avin.runtime.state.facade import State
from avin.system.terminal.inbox import TerminalInbox
from avin.system.terminal.outbox import TerminalOutbox
from avin.system.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData


class TerminalActor:
    def __init__(
        self,
        ctx: Context,
        data: TerminalSessionData | None = None,
    ) -> None:
        self._ctx = ctx
        self._notify_cb: Callable[[], None] | None = None

        if data is None:
            data = TerminalSessionData.default()

        account = (
            Account.new(data.account, "dbg_tmp_id")
            if data.account is not None
            else None
        )
        self._kernel = Kernel(
            ctx=self._ctx,
            venue=data.venue,
            account=account,
        )
        self._session = TerminalSession.build(
            data=data,
            ctx=self._ctx,
            bus=self._kernel.bus,
            state=self._kernel.state,
            data_engine=self._kernel.data_engine,
            spawn=self._kernel.spawn,
            flush=self._flush,
        )

        self._inbox = TerminalInbox()
        self._outbox = TerminalOutbox(self._kernel.bus, self._session)
        self._register_bus()

        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._running = False

    @property
    def bus(self) -> Bus:
        return self._kernel.bus

    @property
    def state(self) -> State:
        return self._kernel.state

    @property
    def session(self) -> TerminalSession:
        return self._session

    @property
    def inbox(self) -> TerminalInbox:
        return self._inbox

    @property
    def outbox(self) -> TerminalOutbox:
        return self._outbox

    def start(self, notify_cb: Callable[[], None]) -> None:
        if self._thread is not None and self._thread.is_alive():
            return

        self._notify_cb = notify_cb
        self._outbox.clear()
        self._outbox.start()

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

        self._running = False
        self._inbox.stop()
        self._outbox.stop()
        self._loop.call_soon_threadsafe(self._kernel.stop)

        self._thread.join(timeout=5.0)
        self._thread = None
        self._loop = None
        self._notify_cb = None

    def _register_bus(self) -> None:
        bus = self._kernel.bus
        bus.register(AddIndicator, self._on_indicator_cmd)
        bus.register(RemoveIndicator, self._on_indicator_cmd)
        bus.register(ClearIndicators, self._on_indicator_cmd)

    def _thread_entry(self) -> None:
        uvloop.run(self._run())

    async def _run(self) -> None:
        loop = asyncio.get_running_loop()
        self._loop = loop
        self._inbox.start(loop)
        self._running = True

        await self._kernel.start(on_started=self._session.activate_current)
        self._ready.set()

        pump_task = asyncio.create_task(self._pump_inbox())
        try:
            await self._kernel.run_loop(on_flush=self._flush)
        finally:
            pump_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await pump_task
            await self._kernel.shutdown()
            self._inbox.stop()
            self._running = False

    async def _pump_inbox(self) -> None:
        while self._running and not self._inbox.is_closed:
            cmd = await self._inbox.get()
            if cmd is None or not self._running:
                self._kernel.stop()
                return

            self._kernel.send_command(cmd)
            for next_cmd in self._inbox.drain_commands():
                self._kernel.send_command(next_cmd)

    def _on_indicator_cmd(self, _cmd: AnyCommand) -> None:
        raise NotImplementedError()

    def _flush(self) -> None:
        if not self._outbox.is_empty and self._notify_cb is not None:
            self._notify_cb()
