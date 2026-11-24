# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

import click
from avin.cli.instruments import instruments


@click.group()
def cli() -> None:
    """AVIN command line interface."""


cli.add_command(instruments)


def main() -> None:
    try:
        cli()
    except Exception as exc:
        click.ClickException(str(exc)).show()
        sys.exit(1)


if __name__ == "__main__":
    main()
