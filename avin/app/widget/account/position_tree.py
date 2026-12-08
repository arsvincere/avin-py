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

from avin.app.widget.account.position_item import PositionItem
from avin.domain.account.position import Position
from avin.domain.command.position import ClosePosition
from avin.tool.protocol import CommandSink
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QMenu,
    QTreeWidget,
    QWidget,
)


class PositionTree(QTreeWidget):
    def __init__(
        self,
        sink: CommandSink,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._sink = sink
        self._setup_ui()

    def set(self, positions: Sequence[Position]) -> None:
        self.clear()
        items = [PositionItem(p) for p in positions]
        self.add_top_level_items(items)

    def _setup_ui(self) -> None:
        self.set_header_labels(["Ticker", "Dir", "Qty", "Avg Price", "Val"])
        self.set_root_is_decorated(False)
        self.set_alternating_row_colors(True)
        self.set_sorting_enabled(True)
        self.set_selection_mode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.set_selection_behavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.set_context_menu_policy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

        header = self.header()
        header.set_stretch_last_section(False)
        header.set_section_resize_mode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            header.set_section_resize_mode(
                col, QHeaderView.ResizeMode.ResizeToContents
            )

    def _on_context_menu(self, pos: QPoint) -> None:
        item = self.item_at(pos)
        if item is None:
            return

        assert isinstance(item, PositionItem)
        menu = QMenu(self)
        close_action = QAction("Close Position", menu)
        close_action.triggered.connect(
            lambda _checked=False, target=item.position: self._sink.send(
                ClosePosition(target.iid)
            )
        )
        menu.add_action(close_action)
        menu.exec(self.viewport().map_to_global(pos))
