# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import time

import click
from avin.app.cli.types import INSTRUMENT_ID, MARKET_DATA, PROVIDER, YEAR
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.service.facade import Service
from avin.storage.data_key import DataKey
from avin.workspace.root import Workspace

log = logging.getLogger(__name__)

_ATTEMPTS = range(1, 101)
_DELAY = 60

CliCtx = tuple[Workspace, Service]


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
@click.pass_obj
def info(obj: CliCtx, provider: Provider | None) -> None:
    """Show summary of cached market data."""

    _, service = obj
    result = service.data.info(provider)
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
@click.pass_obj
def download(
    obj: CliCtx,
    provider: Provider,
    instrument: InstrumentId,
    md: MarketData,
    year: Year | None,
) -> None:
    """Download historical market data."""

    _, service = obj
    click.echo(f"Downloading {md} for {instrument} ({provider})...")
    result = service.data.download(provider, instrument, md, year)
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
@click.pass_obj
def convert(
    obj: CliCtx,
    provider: Provider,
    instrument: InstrumentId,
    source: MarketData,
    target: MarketData,
    year: Year | None,
) -> None:
    """Convert market data to another timeframe or type."""

    _, service = obj
    click.echo(
        f"Converting {source} -> {target} for {instrument} ({provider})..."
    )
    result = service.data.convert(provider, instrument, source, target, year)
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
@click.pass_obj
def update(
    obj: CliCtx,
    provider: Provider | None,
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

    _, service = obj
    prefix = (
        DataKey(provider, instrument, md) if provider is not None else None
    )
    result = service.data.update(prefix)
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
@click.pass_obj
def delete(
    obj: CliCtx,
    provider: Provider | None,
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

    _, service = obj
    if provider is not None:
        key = DataKey(provider, instrument, md, year)
        if not yes:
            click.confirm(f"Delete market data '{key}'?", abort=True)
        result = service.data.delete(key)
        click.echo(result.report())
        return

    if not yes:
        click.confirm("Delete market data for ALL providers?", abort=True)

    for item in Provider:
        result = service.data.delete(DataKey(item))
        click.echo(result.report())


@data.command("sync")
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
@click.pass_obj
def sync(
    obj: CliCtx,
    force: bool,
    status: bool,
) -> None:
    """Sync market data with data.toml manifest."""

    ws, service = obj
    for i in _ATTEMPTS:
        try:
            result = service.data.sync(ws.data, force=force, status=status)
            click.echo(result.report())
            return
        except Exception as exc:
            msg = f"Failed to sync (attempt {i}/{_ATTEMPTS[-1]}): {exc}"
            log.exception(msg)
            time.sleep(_DELAY)


@data.command("prune")
@click.pass_obj
def prune(obj: CliCtx) -> None:
    """Remove cached market data not listed in data.toml."""

    ws, service = obj
    result = service.data.prune(ws.data)
    click.echo(result.report())
