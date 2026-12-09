# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Protocol

from avin.domain.command.any import AnyCommand


class CommandSink(Protocol):
    def send_command(self, cmd: AnyCommand) -> None: ...
