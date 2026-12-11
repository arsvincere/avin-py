# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

import click
from avin.app.cli.data import data
from avin.app.cli.instruments import instruments
from avin.service.facade import Service
from avin.workspace.log import setup_logging
from avin.workspace.root import Workspace

_NO_WORKSPACE_COMMANDS = frozenset({"init", "new"})


@click.group()
@click.pass_context
def cli(ctx: click.Context) -> None:
    """AVIN command line interface."""

    if ctx.invoked_subcommand in _NO_WORKSPACE_COMMANDS:
        return

    ws = Workspace.get()
    service = Service(ws)
    setup_logging(ws)

    ctx.obj = (ws, service)


cli.add_command(instruments)
cli.add_command(data)


def main() -> None:
    try:
        cli()
    except Exception as exc:
        click.ClickException(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
