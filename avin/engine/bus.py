# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable
from typing import Any


class Bus:
    def __init__(self) -> None:
        self._cmd_handlers: dict[type[Any], Callable[[Any], None]] = {}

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

    def send(self, cmd: object) -> None:
        cmd_type = type(cmd)
        handler = self._cmd_handlers.get(cmd_type)
        if handler is None:
            raise LookupError(
                f"No command handler registered for {cmd_type.__name__}"
            )

        handler(cmd)

    def clear(self) -> None:
        self._cmd_handlers.clear()
