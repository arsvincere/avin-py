# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from avin.app.style.manager import StyleManager
from avin.app.style.theme import DARK_THEME
from avin.app.terminal.window import TerminalMainWindow
from avin.runtime.context import Context
from avin.workspace.log import setup_logging
from PySide6.QtWidgets import QApplication


def main() -> int:
    ctx = Context.default()
    setup_logging(ctx.wsp)

    app = QApplication(sys.argv)
    app.set_application_name("AVIN Terminal")
    app.set_organization_name("AVIN")

    StyleManager(DARK_THEME).apply(app)

    window = TerminalMainWindow(ctx)
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
