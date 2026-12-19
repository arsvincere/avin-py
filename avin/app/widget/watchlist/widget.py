# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtWidgets import QVBoxLayout, QWidget

from avin.app.ui_context import UiContext
from avin.app.widget.watchlist.toolbar import WatchlistToolBar
from avin.app.widget.watchlist.tree import WatchlistTree
from avin.domain.command.instrument import LoadUserWatchlists, LoadWatchlist
from avin.domain.event.instrument import UserWatchlistsLoaded, WatchlistLoaded
from avin.domain.instrument.watchlist import Watchlist


class WatchlistWidget(QWidget):
    def __init__(
        self,
        ui: UiContext,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._ui = ui

        self._setup_ui()
        self._subscribe_bus()

        self._ui.sink.send_command(LoadUserWatchlists())

    def set_current(self, watchlist: Watchlist) -> None:
        self._toolbar.set_current(watchlist.name)
        self._tree.set_watchlist(watchlist)

    def _setup_ui(self) -> None:
        self._toolbar = WatchlistToolBar(self._ui, parent=self)
        self._tree = WatchlistTree(self._ui, parent=self)

        layout = QVBoxLayout(self)
        layout.set_contents_margins(0, 0, 0, 0)
        layout.set_spacing(0)
        layout.add_widget(self._toolbar)
        layout.add_widget(self._tree)

    def _subscribe_bus(self) -> None:
        self._ui.bus.subscribe(UserWatchlistsLoaded, self._on_user_watchlists)
        self._ui.bus.subscribe(WatchlistLoaded, self._on_watchlist_loaded)

    def _on_user_watchlists(self, event: UserWatchlistsLoaded) -> None:
        names = event.names
        if len(names) > 0:
            self._toolbar.set_watchlists(event.names)
            self._ui.sink.send_command(LoadWatchlist(names[0]))

    def _on_watchlist_loaded(self, event: WatchlistLoaded) -> None:
        self.set_current(event.watchlist)
