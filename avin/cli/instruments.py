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
from avin.service import Service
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
        service.delete(item)
    click.echo(f"Deleted cached instruments for {target}.")


@instruments.command("info")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter summary by data provider.",
)
def info(provider: DataProvider | None) -> None:
    """Show summary of cached instruments."""
    providers = [provider] if provider is not None else list(DataProvider)
    service = Service.instrument()
    stats = [row for item in providers for row in service.info(item)]
    if not stats:
        click.echo("No cached instruments found.")
        return

    click.echo(render_instruments_info(stats))


@instruments.command("list")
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
    help="Max instruments per provider (0 for all).",
)
@click.option(
    "-s",
    "--short",
    is_flag=True,
    help="Show only InstrumentId values.",
)
def list_(
    provider: DataProvider | None,
    exchange: Exchange | None,
    category: Category | None,
    limit: int,
    short: bool,
) -> None:
    """List cached instruments grouped by provider."""
    providers = [provider] if provider is not None else list(DataProvider)
    service = Service.instrument()

    blocks: list[str] = []
    for item in providers:
        found = service.list(item, exchange=exchange, category=category)
        if not found:
            continue
        shown = found[:limit] if limit > 0 else found
        blocks.append(
            render_instruments_group(
                item,
                shown,
                total=len(found),
                short=short,
            )
        )

    if not blocks:
        click.echo("No cached instruments found.")
        return

    click.echo("\n\n".join(blocks))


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
    default=50,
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
    click.echo(render_instruments_search(shown, total=len(found)))


@instruments.command("prune")
def prune() -> None:
    """Remove cached instruments for providers not listed in data.toml."""
    allowed = Workspace.get().data.providers
    service = Service.instrument()
    removed = service.prune(allowed)
    if not removed:
        click.echo("Nothing to prune.")
        return

    names = ", ".join(str(p) for p in removed)
    click.echo(f"Pruned cached instruments for: {names}.")
