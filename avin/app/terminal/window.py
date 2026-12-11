# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

import logging

from avin.app.widget.account.widget import AccountWidget
from avin.app.widget.watchlist.widget import WatchlistWidget
from avin.core.bus import Bus
from avin.domain.event.any import AnyEvent
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionOpened,
    PositionUpdated,
)
from avin.sdk.context import Context
from avin.system.terminal.facade import Terminal
from PySide6.QtCore import QCoreApplication, Qt, Signal
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QDockWidget,
    QLabel,
    QMainWindow,
    QWidget,
)

log = logging.getLogger(__name__)


class TerminalMainWindow(QMainWindow):
    _wakeup = Signal()

    def __init__(
        self,
        ctx: Context,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._terminal = Terminal(ctx)
        self._bus = Bus()

        self._setup_window()
        self._setup_dock_options()
        self._setup_central_widget()
        self._setup_watchlist_dock()
        self._setup_account_dock()
        self._setup_right_dock()
        self._connect_signals()

        self._sync_initial_state()
        self._terminal.start(self._wakeup.emit)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._terminal.stop()
        super().close_event(event)

    def _setup_window(self) -> None:
        self.set_window_title("AVIN Terminal")
        self.resize(1280, 720)

    def _setup_dock_options(self) -> None:
        options = (
            QMainWindow.DockOption.AllowNestedDocks
            | QMainWindow.DockOption.AllowTabbedDocks
            | QMainWindow.DockOption.AnimatedDocks
        )
        self.set_dock_options(options)

        self.set_corner(
            Qt.Corner.TopLeftCorner,
            Qt.DockWidgetArea.LeftDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.BottomLeftCorner,
            Qt.DockWidgetArea.LeftDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.TopRightCorner,
            Qt.DockWidgetArea.RightDockWidgetArea,
        )
        self.set_corner(
            Qt.Corner.BottomRightCorner,
            Qt.DockWidgetArea.RightDockWidgetArea,
        )

    def _setup_central_widget(self) -> None:
        label = QLabel("Hello, AVIN!", parent=self)
        label.set_alignment(Qt.AlignmentFlag.AlignCenter)
        self.set_central_widget(label)

    def _setup_watchlist_dock(self) -> None:
        self._watchlist = WatchlistWidget(
            bus=self._bus,
            sink=self._terminal.inbox,
            parent=self,
        )

        dock = QDockWidget("Watchlist", parent=self)
        dock.set_object_name("WatchlistDock")
        dock.set_widget(self._watchlist)
        self.add_dock_widget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)

    def _setup_account_dock(self) -> None:
        self._account = AccountWidget(
            bus=self._bus,
            sink=self._terminal.inbox,
            parent=self,
        )

        dock = QDockWidget("Account", parent=self)
        dock.set_object_name("AccountDock")
        dock.set_widget(self._account)
        self.add_dock_widget(Qt.DockWidgetArea.BottomDockWidgetArea, dock)

    def _setup_right_dock(self) -> None:
        label = QLabel("Right Panel", parent=self)
        label.set_alignment(Qt.AlignmentFlag.AlignCenter)
        label.set_fixed_width(200)

        dock = QDockWidget("Order Book", parent=self)
        dock.set_object_name("RightDock")
        dock.set_widget(label)
        self.add_dock_widget(Qt.DockWidgetArea.RightDockWidgetArea, dock)

    def _connect_signals(self) -> None:
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self._terminal.stop)

        self._wakeup.connect(self._on_wakeup)

    def _sync_initial_state(self) -> None:
        self._watchlist.set_watchlists(self._terminal.watchlists)
        if self._terminal.session.watchlist is not None:
            self._watchlist.set_current(self._terminal.session.watchlist)
        if self._terminal.session.account is not None:
            self._account.set_account(self._terminal.session.account)

    def _on_wakeup(self) -> None:
        for event in self._terminal.outbox.drain_events():
            log.info(event)
            self._bus.publish(event)

    def _handle_event(self, event: AnyEvent) -> None:
        match event:
            case (
                OrderPosted()
                | OrderAmended()
                | OrderFilled()
                | OrderCanceled()
                | OrderRejected()
            ):
                self._account.set_orders(self._terminal.session.orders)

            case PositionOpened() | PositionUpdated() | PositionClosed():
                self._account.set_positions(self._terminal.session.positions)

            case _:
                print(event)
                pass
