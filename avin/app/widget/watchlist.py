# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist

gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GObject, Gtk  # noqa: E402


class _WatchlistRow(GObject.Object):
    """Обертка над InstrumentId для хранения в модели GTK."""

    def __init__(self, iid: InstrumentId) -> None:
        super().__init__()
        self.iid = iid


class WatchlistWidget(Gtk.Box):
    def __init__(self) -> None:
        super().__init__(orientation=Gtk.Orientation.VERTICAL)

        # 1. Хранилище данных (принимает только объекты GObject)
        self._store = Gio.ListStore(item_type=_WatchlistRow)

        # 2. Модель выделения (нужна для работы ColumnView)
        selection = Gtk.SingleSelection(model=self._store)

        # 3. Сама таблица
        self._view = Gtk.ColumnView(model=selection)

        # 4. Настройка колонки Ticker
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self._on_ticker_setup)
        factory.connect("bind", self._on_ticker_bind)

        column = Gtk.ColumnViewColumn(title="Ticker", factory=factory)
        self._view.append_column(column)

        self.append(self._view)

    def set_watchlist(self, wl: Watchlist) -> None:
        self._store.remove_all()
        for iid in wl:
            self._store.append(_WatchlistRow(iid))

    def _on_ticker_setup(
        self,
        factory: Gtk.SignalListItemFactory,
        list_item: Gtk.ListItem,
    ) -> None:
        # Вызывается один раз при создании пустой ячейки
        label = Gtk.Label(xalign=0.0)
        list_item.set_child(label)

    def _on_ticker_bind(
        self,
        factory: Gtk.SignalListItemFactory,
        list_item: Gtk.ListItem,
    ) -> None:
        # Вызывается при привязке данных к ячейке (и при переиспользовании)
        label = list_item.get_child()
        row = list_item.get_item()
        assert isinstance(label, Gtk.Label)
        assert isinstance(row, _WatchlistRow)

        label.set_text(str(row.iid.ticker))
