# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import click

from avin.cli.types import INSTRUMENT_ID, MARKET_DATA, PROVIDER, YEAR
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.year import Year
from avin.service.facade import Service
from avin.storage.market_data_key import MarketDataKey
from avin.workspace.workspace import Workspace


@click.group()
def data() -> None:
    """Manage market data."""


@data.command("info")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
def info(provider: DataProvider | None) -> None:
    """Show summary of cached market data."""

    result = Service.data().info(provider)
    click.echo(result.report())


@data.command("download")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    required=True,
    help="Instrument ID (e.g. bybit.perpetual.btcusdt).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    required=True,
    help="Market data type (e.g. bar_1m, bar_1h).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to download (defaults to all available history).",
)
def download(
    provider: DataProvider,
    instrument: InstrumentId,
    md: MarketData,
    year: Year | None,
) -> None:
    """Download historical market data."""

    click.echo(f"Downloading {md} for {instrument} ({provider})...")
    result = Service.data().download(provider, instrument, md, year)
    click.echo(result.report())


@data.command("convert")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    required=True,
    help="Data provider name.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    required=True,
    help="Instrument ID (e.g. bybit.perpetual.btcusdt).",
)
@click.option(
    "-d",
    "--data",
    "source",
    type=MARKET_DATA,
    required=True,
    help="Source market data type (e.g. bar_1m).",
)
@click.option(
    "-t",
    "--target",
    type=MARKET_DATA,
    required=True,
    help="Target market data type (e.g. bar_5m).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to convert (defaults to all available years).",
)
def convert(
    provider: DataProvider,
    instrument: InstrumentId,
    source: MarketData,
    target: MarketData,
    year: Year | None,
) -> None:
    """Convert market data to another timeframe or type."""
    click.echo(
        f"Converting {source} -> {target} for {instrument} ({provider})..."
    )
    result = Service.data().convert(
        provider, instrument, source, target, year
    )
    click.echo(result.report())


@data.command("update")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    default=None,
    help="Filter by instrument ID (requires --provider).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    default=None,
    help="Filter by market data type (requires --instrument).",
)
def update(
    provider: DataProvider | None,
    instrument: InstrumentId | None,
    md: MarketData | None,
) -> None:
    """Update cached market data to the latest completed bars."""

    if provider is None and instrument is not None:
        raise click.UsageError(
            "Cannot specify '--instrument' or '--data' without '--provider'."
        )
    if instrument is None and md is not None:
        raise click.UsageError(
            "Cannot specify '--data' without '--instrument'."
        )

    prefix = (
        MarketDataKey(provider, instrument, md)
        if provider is not None
        else None
    )
    result = Service.data().update(prefix)
    click.echo(result.report())


@data.command("delete")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Data provider name (if omitted, deletes data for all providers).",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    default=None,
    help="Instrument ID (requires --provider).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    default=None,
    help="Market data type (requires --instrument).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Year to delete (requires --data).",
)
@click.option(
    "-Y",
    "--yes",
    is_flag=True,
    help="Confirm deletion without prompt.",
)
def delete(
    provider: DataProvider | None,
    instrument: InstrumentId | None,
    md: MarketData | None,
    year: Year | None,
    yes: bool,
) -> None:
    """Delete cached market data."""
    if provider is None and (
        instrument is not None or md is not None or year is not None
    ):
        raise click.UsageError(
            "Cannot specify '--instrument', '--data' or '--year' "
            "without '--provider'."
        )
    if instrument is None and (md is not None or year is not None):
        raise click.UsageError(
            "Cannot specify '--data' or '--year' without '--instrument'."
        )
    if md is None and year is not None:
        raise click.UsageError("Cannot specify '--year' without '--data'.")

    if provider is not None:
        key = MarketDataKey(provider, instrument, md, year)
        if not yes:
            click.confirm(f"Delete market data '{key}'?", abort=True)
        result = Service.data().delete(key)
        click.echo(result.report())
        return

    if not yes:
        click.confirm("Delete market data for ALL providers?", abort=True)

    service = Service.data()
    for item in DataProvider:
        result = service.delete(MarketDataKey(item))
        click.echo(result.report())


@data.command("sync")
@click.option(
    "-p",
    "--provider",
    type=PROVIDER,
    default=None,
    help="Filter by data provider.",
)
@click.option(
    "-i",
    "--instrument",
    type=INSTRUMENT_ID,
    default=None,
    help="Filter by instrument ID (requires --provider).",
)
@click.option(
    "-d",
    "--data",
    "md",
    type=MARKET_DATA,
    default=None,
    help="Filter by market data type (requires --instrument).",
)
@click.option(
    "-y",
    "--year",
    type=YEAR,
    default=None,
    help="Filter by year (requires --data).",
)
@click.option(
    "-f",
    "--force",
    is_flag=True,
    help="Re-download existing files from scratch.",
)
@click.option(
    "-s",
    "--status",
    is_flag=True,
    help="Show sync plan without making any changes.",
)
def sync(
    provider: DataProvider | None,
    instrument: InstrumentId | None,
    md: MarketData | None,
    year: Year | None,
    force: bool,
    status: bool,
) -> None:
    """Sync market data with data.toml manifest."""
    if provider is None and (
        instrument is not None or md is not None or year is not None
    ):
        raise click.UsageError(
            "Cannot specify '--instrument', '--data' or '--year' "
            "without '--provider'."
        )
    if instrument is None and (md is not None or year is not None):
        raise click.UsageError(
            "Cannot specify '--data' or '--year' without '--instrument'."
        )
    if md is None and year is not None:
        raise click.UsageError("Cannot specify '--year' without '--data'.")
    if force and status:
        raise click.UsageError(
            "Cannot specify both '--force' and '--status'."
        )

    prefix = (
        MarketDataKey(provider, instrument, md, year)
        if provider is not None
        else None
    )
    manifest = Workspace.get().data
    result = Service.data().sync(
        manifest, prefix=prefix, force=force, status=status
    )
    click.echo(result.report())


@data.command("prune")
def prune() -> None:
    """Remove cached market data not listed in data.toml."""

    manifest = Workspace.get().data
    result = Service.data().prune(manifest)
    click.echo(result.report())
