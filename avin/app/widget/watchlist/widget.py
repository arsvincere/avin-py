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
from avin.app.widget.watchlist.item import WatchlistItem
from avin.domain.instrument.instrument_id import InstrumentId
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)


class WatchlistWidget(QTreeWidget):
    instrument_selected = Signal(InstrumentId)
    instrument_activated = Signal(InstrumentId)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._watchlist: Watchlist | None = None
        self._setup_ui()
        self._connect_signals()

    @property
    def watchlist(self) -> Watchlist | None:
        return self._watchlist

    def set(self, watchlist: Watchlist) -> None:
        self.clear()
        self._watchlist = watchlist

        items = [WatchlistItem(iid) for iid in watchlist]
        self.add_top_level_items(items)

    def selected_iid(self) -> InstrumentId | None:
        item = self.current_item()
        assert isinstance(item, WatchlistItem)

        if item is not None:
            return item.iid

        return None

    def _setup_ui(self) -> None:
        self.set_header_labels(["Ticker", "Exchange", "Category"])
        self.set_root_is_decorated(False)
        self.set_alternating_row_colors(True)
        self.set_sorting_enabled(True)
        self.set_selection_mode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.set_selection_behavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        header = self.header()
        header.set_stretch_last_section(False)
        header.set_section_resize_mode(0, QHeaderView.ResizeMode.Stretch)
        header.set_section_resize_mode(
            1, QHeaderView.ResizeMode.ResizeToContents
        )
        header.set_section_resize_mode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )

    def _connect_signals(self) -> None:
        self.currentItemChanged.connect(self._on_current_item_changed)
        self.itemDoubleClicked.connect(self._on_item_double_clicked)

    def _on_current_item_changed(
        self,
        current: QTreeWidgetItem | None,
        _previous: QTreeWidgetItem | None,
    ) -> None:
        if isinstance(current, WatchlistItem):
            self.instrument_selected.emit(current.iid)

    def _on_item_double_clicked(
        self,
        item: QTreeWidgetItem,
        _column: int,
    ) -> None:
        if isinstance(item, WatchlistItem):
            self.instrument_activated.emit(item.iid)
