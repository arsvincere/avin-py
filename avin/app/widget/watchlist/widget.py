# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from avin.app.widget.watchlist.toolbar import WatchlistToolBar
from avin.app.widget.watchlist.tree import WatchlistTree
from avin.core.bus import Bus
from avin.domain.command.protocol import CommandSink
from avin.domain.event.instrument import WatchlistChanged
from avin.domain.instrument.watchlist import Watchlist
from PySide6.QtWidgets import QVBoxLayout, QWidget


class WatchlistWidget(QWidget):
    def __init__(
        self,
        bus: Bus,
        sink: CommandSink,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._bus = bus
        self._sink = sink

        self._setup_ui()

    def _subscribe_events(self) -> None:
        self._bus.subscribe(WatchlistChanged, self._on_watchlist_changed)

    def _on_watchlist_changed(self, event: WatchlistChanged) -> None:
        self._toolbar.set_current(event.watchlist.name)
        self._tree.set(event.watchlist)

    def set_watchlists(self, names: Sequence[str]) -> None:
        self._toolbar.set_watchlists(names)

    def set_current(self, watchlist: Watchlist) -> None:
        self._toolbar.set_current(watchlist.name)
        self._tree.set(watchlist)

    def _setup_ui(self) -> None:
        self._toolbar = WatchlistToolBar(self._sink, parent=self)
        self._tree = WatchlistTree(self._sink, parent=self)

        layout = QVBoxLayout(self)
        layout.set_contents_margins(0, 0, 0, 0)
        layout.set_spacing(0)
        layout.add_widget(self._toolbar)
        layout.add_widget(self._tree)
