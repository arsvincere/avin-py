# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.app.widget.watchlist.row import WatchlistRow
from avin.domain.instrument.watchlist import Watchlist

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GObject, Gtk  # noqa


class WatchlistWidget(Gtk.Box):
    iid_clicked = GObject.Signal(  # type: ignore
        name="iid-clicked",
        arg_types=(object,),
        return_type=None,
    )
    iid_dbl_clicked = GObject.Signal(  # type: ignore
        name="iid-dbl-clicked",
        arg_types=(object,),
        return_type=None,
    )

    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        self._create()
        self._connect()

    def set_watchlist(self, wl: Watchlist) -> None:
        self._store.remove_all()
        for iid in wl:
            self._store.append(WatchlistRow(iid))

    def _create(self) -> None:
        # 1. Хранилище данных (принимает только объекты GObject)
        self._store = Gio.ListStore(item_type=WatchlistRow)

        # 2. Модель выделения
        self._selection = Gtk.SingleSelection(
            model=self._store,
            autoselect=False,
        )

        # 3. Сама таблица
        self._view = Gtk.ColumnView(model=self._selection)

        # 4. Настройка колонки Ticker
        self._factory = Gtk.SignalListItemFactory()
        column = Gtk.ColumnViewColumn(title="Ticker", factory=self._factory)
        self._view.append_column(column)

        self.append(self._view)

    def _connect(self) -> None:
        self._factory.connect("setup", self._on_row_setup)
        self._factory.connect("bind", self._on_row_bind)

        self._selection.connect(
            "selection-changed",
            self._on_selection_changed,
        )
        self._view.connect(
            "activate",
            self._on_row_activated,
        )

    def _on_row_setup(
        self,
        factory: Gtk.SignalListItemFactory,
        list_item: Gtk.ListItem,
    ) -> None:
        # Вызывается один раз при создании пустой ячейки
        label = Gtk.Label(xalign=0.0)
        list_item.set_child(label)

    def _on_row_bind(
        self,
        factory: Gtk.SignalListItemFactory,
        list_item: Gtk.ListItem,
    ) -> None:
        # Вызывается при привязке данных к ячейке (и при переиспользовании)
        label = list_item.get_child()
        row = list_item.get_item()
        assert isinstance(label, Gtk.Label)
        assert isinstance(row, WatchlistRow)

        label.set_text(str(row.iid.ticker))

    def _on_selection_changed(
        self,
        selection: Gtk.SingleSelection,
        position: int,
        n_items: int,
    ) -> None:
        # single click
        row = selection.get_selected_item()
        if row is None:
            return

        assert isinstance(row, WatchlistRow)
        self.iid_clicked.emit(row.iid)

    def _on_row_activated(
        self,
        view: Gtk.ColumnView,
        position: int,
    ) -> None:
        # double click / enter
        row = self._selection.get_item(position)
        assert isinstance(row, WatchlistRow)
        self.iid_dbl_clicked.emit(row.iid)
