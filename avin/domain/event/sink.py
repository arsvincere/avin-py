# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Protocol

from avin.domain.event.any import AnyEvent


class EventSink(Protocol):
    def send_event(self, event: AnyEvent) -> None: ...
