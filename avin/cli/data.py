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


@click.group()
def data() -> None:
    """Manage market data."""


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
