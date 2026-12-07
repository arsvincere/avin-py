# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import gi
from avin.app.terminal.main_window import MainWindow

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk  # noqa: E402


class TerminalApp(Gtk.Application):
    def __init__(self) -> None:
        super().__init__(application_id="info.avin.terminal")

    def do_activate(self) -> None:
        win = MainWindow(self)
        win.present()
