# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.domain.instrument.instrument_id import InstrumentId

gi.require_version("Gtk", "4.0")
from gi.repository import GObject  # noqa: E402


class WatchlistRow(GObject.Object):
    """Обертка над InstrumentId для хранения в модели GTK."""

    def __init__(self, iid: InstrumentId) -> None:
        super().__init__()
        self.iid = iid
