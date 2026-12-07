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
from gi.repository import Gtk  # noqa


class TerminalMainWindow(Gtk.ApplicationWindow):
    def __init__(self, app: Gtk.Application) -> None:
        super().__init__(application=app, title="AVIN Terminal")

        self._create()
        self._connect()

        wl = self._create_test_wl()
        self._watchlist.set_watchlist(wl)

    def _create_test_wl(self) -> Watchlist:
        btc = InstrumentId.parse("bybit.perpetual.btcusdt")
        eth = InstrumentId.parse("bybit.perpetual.ethusdt")
        sol = InstrumentId.parse("bybit.perpetual.solusdt")
        xpr = InstrumentId.parse("bybit.perpetual.xprusdt")

        return Watchlist("test", [btc, eth, sol, xpr])

    def _create(self) -> None:
        self.set_default_size(400, 250)
        self._watchlist = WatchlistWidget()
        self.set_child(self._watchlist)

    def _connect(self) -> None:
        self._watchlist.iid_clicked.connect(self._on_iid_clicked)
        self._watchlist.iid_dbl_clicked.connect(self._on_iid_dbl_clicked)

    def _on_iid_clicked(
        self,
        widget: WatchlistWidget,
        iid: InstrumentId,
    ) -> None:
        # Здесь сырое событие GUI превращается в Intent
        # и отправляется в terminal.inbox (или presenter)
        print(f"Intent: select instrument {iid}")

    def _on_iid_dbl_clicked(
        self,
        widget: WatchlistWidget,
        iid: InstrumentId,
    ) -> None:
        # Здесь сырое событие GUI превращается в Intent
        # и отправляется в terminal.inbox (или presenter)
        print(f"Intent: double click instrument {iid}")
