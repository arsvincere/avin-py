# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.app.runner import run_window
from avin.app.terminal.window import TerminalMainWindow
from avin.runtime.context import Context


def run(ctx: Context) -> int:
    return run_window("AVIN Terminal", TerminalMainWindow, ctx)
