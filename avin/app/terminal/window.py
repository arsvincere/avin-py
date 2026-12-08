# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from avin import Watchlist
from avin.app.widget.watchlist.widget import WatchlistWidget
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
)


class TerminalMainWindow(QMainWindow):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        wl = self._create_test_wl()
        self._watchlist = WatchlistWidget()
        self._watchlist.set(wl)

        self._setup_window()
        self._setup_dock_options()
        self._setup_central_widget()

    def _create_test_wl(self) -> Watchlist:
        return Watchlist.load("Bybit x100")

    def _setup_window(self) -> None:
        self.set_window_title("AVIN Terminal")

    def _setup_dock_options(self) -> None:
        options = (
            QMainWindow.DockOption.AllowNestedDocks
            | QMainWindow.DockOption.AllowTabbedDocks
            | QMainWindow.DockOption.AnimatedDocks
        )
        self.set_dock_options(options)

    def _setup_central_widget(self) -> None:
        self.set_central_widget(self._watchlist)
