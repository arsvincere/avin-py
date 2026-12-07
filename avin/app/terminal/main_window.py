# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.app.widget.watchlist.widget import WatchlistWidget
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402


class MainWindow(Gtk.ApplicationWindow):
    """Главное окно конкретной утилиты (например, Терминала)."""

    def __init__(self, app: Gtk.Application) -> None:
        super().__init__(application=app, title="AVIN Terminal")
        self.set_default_size(400, 250)

        # Создаем экземпляр нашего независимого виджета
        self._watchlist = WatchlistWidget()
        self.set_child(self._watchlist)

        wl = self._create_test_wl()
        self._watchlist.set_watchlist(wl)

    def _create_test_wl(self) -> Watchlist:
        btc = InstrumentId.parse("bybit.perpetual.btcusdt")
        eth = InstrumentId.parse("bybit.perpetual.ethusdt")
        sol = InstrumentId.parse("bybit.perpetual.solusdt")
        xpr = InstrumentId.parse("bybit.perpetual.xprusdt")

        return Watchlist("test", [btc, eth, sol, xpr])
