# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

from avin.app.terminal.app import TerminalApp


def main():
    app = TerminalApp()
    sys.exit(app.run(sys.argv))


if __name__ == "__main__":
    main()
