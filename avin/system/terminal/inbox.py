# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
import enum
import threading
from collections.abc import Iterator

from avin.domain.command.any import AnyCommand


class _Signal(enum.Enum):
    STOP = enum.auto()


type _QueueItem = AnyCommand | _Signal


class TerminalInbox:
    def __init__(self) -> None:
        self._queue: asyncio.Queue[_QueueItem] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread_ident: int | None = None
        self._closed = True

    @property
    def is_empty(self) -> bool:
        if self._queue is None:
            return True

        return self._queue.empty()

    @property
    def is_closed(self) -> bool:
        return self._closed

    def start(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop
        self._thread_ident = threading.get_ident()
        self._queue = asyncio.Queue()
        self._closed = False

    def stop(self) -> None:
        if self._closed:
            return

        self._closed = True
        self._enqueue(_Signal.STOP)

    def clear(self) -> None:
        if self._queue is None:
            return

        while not self._queue.empty():
            with contextlib.suppress(asyncio.QueueEmpty):
                self._queue.get_nowait()

    def send_command(self, cmd: AnyCommand) -> None:
        if self._closed:
            return

        if self._loop is None or self._queue is None:
            raise RuntimeError("TerminalInbox is not started")

        self._enqueue(cmd)

    def drain_commands(self) -> Iterator[AnyCommand]:
        if self._queue is None:
            return

        while not self._queue.empty():
            with contextlib.suppress(asyncio.QueueEmpty):
                item = self._queue.get_nowait()
                if item is _Signal.STOP:
                    self._closed = True
                    return

                yield item

    async def get(self) -> AnyCommand | None:
        if self._queue is None:
            raise RuntimeError("TerminalInbox is not started")

        item = await self._queue.get()
        if item is _Signal.STOP:
            self._closed = True
            return None

        return item

    def _enqueue(self, item: _QueueItem) -> None:
        if self._loop is None or self._queue is None:
            return

        if threading.get_ident() == self._thread_ident:
            self._queue.put_nowait(item)
        else:
            self._loop.call_soon_threadsafe(self._queue.put_nowait, item)
