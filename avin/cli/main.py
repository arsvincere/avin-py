# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

import sys

import click

from avin.cli.data import data
from avin.cli.instruments import instruments
from avin.workspace import Workspace, setup_logging

_NO_WORKSPACE_COMMANDS = frozenset({"init", "new"})


@click.group()
@click.pass_context
def cli(ctx: click.Context) -> None:
    """AVIN command line interface."""

    if ctx.invoked_subcommand in _NO_WORKSPACE_COMMANDS:
        return

    ws = Workspace.get()
    setup_logging(ws)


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
