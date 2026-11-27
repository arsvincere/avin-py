# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import sys

import click

from avin.cli.types import CATEGORY, EXCHANGE, PROVIDER
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.service.facade import Service
from avin.workspace import Workspace


@click.group()
def instruments() -> None:
    """Manage cached instruments."""


@instruments.command("cache")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (defaults to all providers in data.toml).",
)
def cache(provider: DataProvider | None) -> None:
    """Download and cache instruments from data providers."""

    providers = (
        [provider] if provider is not None else Workspace.get().data.providers
    )
    if not providers:
        click.echo("No providers configured in data.toml.")
        return

    service = Service.instrument()
    has_errors = False
    for item in providers:
        click.echo(f"Caching instruments for {item}...")
        try:
            result = service.cache(item)
        except Exception as exc:
            has_errors = True
            click.secho(f"Error: {exc}", fg="red", err=True)
            continue
        click.echo(result.report())

    if has_errors:
        sys.exit(1)


@instruments.command("info")
def info() -> None:
    """Show summary of cached instruments."""

    result = Service.instrument().info()
    click.echo(result.report())


@instruments.command("list")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-e",
    "--exchange",
    type=EXCHANGE,
    default=None,
    help="Filter by exchange.",
)
@click.option(
    "-c",
    "--category",
    type=CATEGORY,
    default=None,
    help="Filter by instrument category (requires --exchange).",
)
@click.option(
    "-l",
    "--limit",
    type=click.IntRange(min=0),
    default=10,
    show_default=True,
    help="Max instruments to show (0 for all).",
)
def list_(
    provider: DataProvider,
    exchange: Exchange | None,
    category: Category | None,
    limit: int,
) -> None:
    """List cached instrument IDs."""

    service = Service.instrument()
    found = service.get_list(provider, exchange=exchange, category=category)
    shown = found[:limit] if limit > 0 else found

    for instrument in shown:
        click.echo(str(instrument.iid))

    if len(shown) < len(found):
        click.echo(f"... ({len(shown)} of {len(found)})")


@instruments.command("search")
@click.argument("query", type=str, default="")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.option(
    "-e",
    "--exchange",
    type=EXCHANGE,
    default=None,
    help="Filter by exchange.",
)
@click.option(
    "-c",
    "--category",
    type=CATEGORY,
    default=None,
    help="Filter by instrument category.",
)
@click.option(
    "-l",
    "--limit",
    type=click.IntRange(min=0),
    default=10,
    show_default=True,
    help="Max instruments to show (0 for all).",
)
def search(
    query: str,
    provider: DataProvider | None,
    exchange: Exchange | None,
    category: Category | None,
    limit: int,
) -> None:
    """Search cached instruments by InstrumentId or name."""
    service = Service.instrument()
    found = service.search(
        query,
        provider=provider,
        exchange=exchange,
        category=category,
    )
    if not found:
        msg = (
            f"No instruments matching '{query}'."
            if query
            else "No cached instruments found."
        )
        click.echo(msg)
        return

    shown = found[:limit] if limit > 0 else found
    for i in shown:
        click.echo(f"{i.provider}: {i.iid}")

    if len(shown) < len(found):
        click.echo(f"... ({len(shown)} of {len(found)})")


@instruments.command("prune")
def prune() -> None:
    """Remove cached instruments for providers not listed in data.toml."""

    allowed = Workspace.get().data.providers
    result = Service.instrument().prune(allowed)
    click.echo(result.report())


@instruments.command("delete")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (if omitted, deletes cache for all providers).",
)
@click.option(
    "-Y",
    "--yes",
    is_flag=True,
    help="Confirm deletion without prompt.",
)
def delete(provider: DataProvider | None, yes: bool) -> None:
    """Delete cached instruments."""

    providers = [provider] if provider is not None else list(DataProvider)
    target = str(provider) if provider is not None else "ALL providers"

    if not yes:
        click.confirm(
            f"Delete cached instruments for {target}?",
            abort=True,
        )

    service = Service.instrument()
    for item in providers:
        result = service.delete(item)
        click.echo(result.report())
