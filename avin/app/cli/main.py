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
from avin.app.terminal.main import run as run_terminal
from avin.sdk.context import Context
from avin.workspace.log import setup_logging
from avin.workspace.root import Workspace

_NO_WORKSPACE_COMMANDS = frozenset({"init", "new"})


@click.group(invoke_without_command=True)
@click.pass_context
def cli(click_ctx: click.Context) -> None:
    """AVIN command line interface."""

    if click_ctx.invoked_subcommand in _NO_WORKSPACE_COMMANDS:
        return

    ws = Workspace.get()
    setup_logging(ws)
    ctx = Context(ws)
    click_ctx.obj = ctx

    if click_ctx.invoked_subcommand is None:
        click.echo("AVIN GUI launcher is not implemented yet.")


cli.add_command(instruments)
cli.add_command(data)


@cli.command("terminal")
@click.pass_obj
def terminal(ctx: Context) -> None:
    """Launch AVIN trading terminal."""

    sys.exit(run_terminal(ctx))


def main() -> None:
    try:
        cli()
    except Exception as exc:
        click.ClickException(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
