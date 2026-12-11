# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys
from collections.abc import Callable

import PySide6  # noqa: F401 # isort: skip
from __feature__ import snake_case  # type: ignore # noqa: F401 # isort: skip

from PySide6.QtWidgets import QApplication, QMainWindow

from avin.app.style.manager import StyleManager
from avin.app.style.theme import DARK_THEME
from avin.runtime.context import Context


def run_window(
    app_name: str,
    window_factory: Callable[[Context], QMainWindow],
    ctx: Context,
) -> int:
    app = QApplication(sys.argv)
    app.set_application_name(app_name)
    app.set_organization_name("AVIN")

    StyleManager(DARK_THEME).apply(app)

    window = window_factory(ctx)
    window.show()

    return app.exec()
