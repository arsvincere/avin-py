# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

import click

from avin.app.terminal.run import run as run_terminal
from avin.runtime.context import Context


@click.command("terminal")
@click.pass_obj
def terminal(ctx: Context) -> None:
    """Launch AVIN trading terminal."""

    sys.exit(run_terminal(ctx))
