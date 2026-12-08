# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections import defaultdict, deque
from collections.abc import Callable
from enum import IntEnum, auto
from typing import Any, Protocol

from avin.domain.id import Id


class Request(Protocol):
    @property
    def request_id(self) -> Id: ...


class Response(Protocol):
    @property
    def request_id(self) -> Id: ...


class _Kind(IntEnum):
    COMMAND = auto()
    EVENT = auto()
    REQUEST = auto()
    RESPONSE = auto()


class Bus:
    def __init__(self) -> None:
        self._cmd_handlers: dict[type[Any], Callable[[Any], None]] = {}
        self._event_subs: defaultdict[
            type[Any], list[Callable[[Any], None]]
        ] = defaultdict(list)
        self._req_handlers: dict[type[Any], Callable[[Any], None]] = {}
        self._pending_requests: dict[Id, Callable[[Any], None]] = {}
        self._queue: deque[tuple[_Kind, Any]] = deque()
        self._dispatching = False

    def register_command[T](
        self,
        cmd_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        if cmd_type in self._cmd_handlers:
            raise ValueError(
                f"Command handler already registered for {cmd_type.__name__}"
            )

        self._cmd_handlers[cmd_type] = handler

    def unregister_command[T](self, cmd_type: type[T]) -> None:
        if cmd_type not in self._cmd_handlers:
            raise LookupError(
                f"No command handler registered for {cmd_type.__name__}"
            )

        del self._cmd_handlers[cmd_type]

    def subscribe[T](
        self,
        event_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        subs = self._event_subs[event_type]
        if handler in subs:
            raise ValueError(
                f"Handler already subscribed to {event_type.__name__}"
            )

        subs.append(handler)

    def unsubscribe[T](
        self,
        event_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        subs = self._event_subs.get(event_type)
        if subs is None or handler not in subs:
            raise LookupError(
                f"Handler is not subscribed to {event_type.__name__}"
            )

        subs.remove(handler)
        if not subs:
            del self._event_subs[event_type]

    def register_request[T: Request](
        self,
        req_type: type[T],
        handler: Callable[[T], None],
    ) -> None:
        if req_type in self._req_handlers:
            raise ValueError(
                f"Request handler already registered for {req_type.__name__}"
            )

        self._req_handlers[req_type] = handler

    def unregister_request[T: Request](self, req_type: type[T]) -> None:
        if req_type not in self._req_handlers:
            raise LookupError(
                f"No request handler registered for {req_type.__name__}"
            )

        del self._req_handlers[req_type]

    def send(self, cmd: object) -> None:
        self._enqueue(_Kind.COMMAND, cmd)

    def publish(self, event: object) -> None:
        self._enqueue(_Kind.EVENT, event)

    def request[TResp: Response](
        self,
        req: Request,
        callback: Callable[[TResp], None],
    ) -> None:
        req_id = req.request_id
        if req_id in self._pending_requests:
            raise ValueError(f"Request with id '{req_id}' is already pending")

        self._pending_requests[req_id] = callback
        self._enqueue(_Kind.REQUEST, req)

    def response(self, resp: Response) -> None:
        self._enqueue(_Kind.RESPONSE, resp)

    def clear(self) -> None:
        self._cmd_handlers.clear()
        self._event_subs.clear()
        self._req_handlers.clear()
        self._pending_requests.clear()
        self._queue.clear()
        self._dispatching = False

    def _enqueue(self, kind: _Kind, item: object) -> None:
        self._queue.append((kind, item))
        if self._dispatching:
            return

        self._dispatching = True
        try:
            while self._queue:
                next_kind, next_item = self._queue.popleft()
                self._dispatch(next_kind, next_item)
        finally:
            self._queue.clear()
            self._dispatching = False

    def _dispatch(self, kind: _Kind, item: object) -> None:
        item_type = type(item)
        match kind:
            case _Kind.COMMAND:
                handler = self._cmd_handlers.get(item_type)
                if handler is None:
                    raise LookupError(
                        "No command handler registered for "
                        f"{item_type.__name__}"
                    )
                handler(item)

            case _Kind.EVENT:
                subs = self._event_subs.get(item_type)
                if not subs:
                    return
                for handler in tuple(subs):
                    handler(item)

            case _Kind.REQUEST:
                req: Request = item  # type: ignore[assignment]
                handler = self._req_handlers.get(item_type)
                if handler is None:
                    self._pending_requests.pop(req.request_id, None)
                    raise LookupError(
                        "No request handler registered for "
                        f"{item_type.__name__}"
                    )
                handler(req)

            case _Kind.RESPONSE:
                resp: Response = item  # type: ignore[assignment]
                callback = self._pending_requests.pop(resp.request_id, None)
                if callback is None:
                    raise LookupError(
                        f"No pending request found for id '{resp.request_id}'"
                    )
                callback(resp)
