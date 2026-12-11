# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable

from avin.domain.command.protocol import CommandSink
from avin.domain.event.protocol import EventSource
from avin.runtime.state.facade import State
from avin.sdk.context import Context
from avin.system.terminal.actor import TerminalActor
from avin.system.terminal.session import TerminalSession
from avin.workspace.terminal.session import TerminalSessionData


class Terminal:
    def __init__(
        self,
        ctx: Context,
        data: TerminalSessionData | None = None,
    ) -> None:
        self._actor = TerminalActor(ctx=ctx, data=data)

    @property
    def inbox(self) -> CommandSink:
        return self._actor.inbox

    @property
    def outbox(self) -> EventSource:
        return self._actor.outbox

    @property
    def session(self) -> TerminalSession:
        return self._actor.session

    @property
    def state(self) -> State:
        return self._actor.state

    @property
    def watchlists(self) -> tuple[str, ...]:
        return self._actor.watchlists

    def start(self, notify_cb: Callable[[], None]) -> None:
        self._actor.start(notify_cb)

    def stop(self) -> None:
        self._actor.stop()
