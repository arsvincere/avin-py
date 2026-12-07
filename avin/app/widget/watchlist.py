# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.domain.instrument.watchlist import Watchlist

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402


class WatchlistWidget(Gtk.Box):
    def __init__(self) -> None:
        super().__init__(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=6,
        )

        self.set_margin_top(12)
        self.set_margin_bottom(12)
        self.set_margin_start(12)
        self.set_margin_end(12)

        self._label = Gtk.Label(label="Инструмент: BTC/USDT")
        self._btn = Gtk.Button(label="Обновить котировку")

        self._btn.connect("clicked", self._on_btn_clicked)

        self.append(self._label)
        self.append(self._btn)

    def _on_btn_clicked(self, button: Gtk.Button) -> None:
        self._label.set_text("Инструмент: ETH/USDT")

    def set_watchlist(self, wl: Watchlist) -> None:
        pass
