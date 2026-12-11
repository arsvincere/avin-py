# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import MagicMock

import avin.app.cli.main as main_mod
import pytest
from avin.app.cli.main import cli
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.year import Year
from avin.storage.data_key import DataKey
from click.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture(autouse=True)
def _use_tmp_workspace(tmp_workspace: object) -> None:
    pass


@pytest.fixture
def mock_data_service(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    service = MagicMock()
    service.info.return_value.report.return_value = "INFO REPORT"
    service.download.return_value.report.return_value = "DOWNLOAD REPORT"
    service.convert.return_value.report.return_value = "CONVERT REPORT"
    service.update.return_value.report.return_value = "UPDATE REPORT"
    service.delete.return_value.report.return_value = "DELETE REPORT"
    service.sync.return_value.report.return_value = "SYNC REPORT"
    service.prune.return_value.report.return_value = "PRUNE REPORT"

    facade_mock = MagicMock(data=service)
    monkeypatch.setattr(
        main_mod,
        "Context",
        lambda ws: MagicMock(wsp=ws, service=facade_mock),
    )
    return service


@pytest.fixture
def mock_manifest(
    tmp_workspace: object, monkeypatch: pytest.MonkeyPatch
) -> MagicMock:
    manifest = MagicMock()
    monkeypatch.setattr(
        type(tmp_workspace), "data", property(lambda self: manifest)
    )
    return manifest


# info -----------------------------------------------------------------------


def test_info_all(runner: CliRunner, mock_data_service: MagicMock) -> None:
    res = runner.invoke(cli, ["data", "info"])
    assert res.exit_code == 0
    assert "INFO REPORT" in res.output
    mock_data_service.info.assert_called_once_with(None)


def test_info_by_provider(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(cli, ["data", "info", "-p", "bybit"])
    assert res.exit_code == 0
    assert "INFO REPORT" in res.output
    mock_data_service.info.assert_called_once_with(Provider.BYBIT)


# download -------------------------------------------------------------------


def test_download_all_years(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "download",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
        ],
    )
    assert res.exit_code == 0
    assert "Downloading Bar 1H" in res.output
    assert "DOWNLOAD REPORT" in res.output
    mock_data_service.download.assert_called_once_with(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
        None,
    )


def test_download_specific_year(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "download",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
            "-y",
            "2025",
        ],
    )
    assert res.exit_code == 0
    mock_data_service.download.assert_called_once_with(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
        Year(2025),
    )


# convert --------------------------------------------------------------------


def test_convert_all_years(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "convert",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1m",
            "-t",
            "bar_5m",
        ],
    )
    assert res.exit_code == 0
    assert "Converting Bar 1M -> Bar 5M" in res.output
    assert "CONVERT REPORT" in res.output
    mock_data_service.convert.assert_called_once_with(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        None,
    )


def test_convert_specific_year(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "convert",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1m",
            "-t",
            "bar_5m",
            "-y",
            "2024",
        ],
    )
    assert res.exit_code == 0
    mock_data_service.convert.assert_called_once_with(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1M,
        MarketData.BAR_5M,
        Year(2024),
    )


# update ---------------------------------------------------------------------


def test_update_all(runner: CliRunner, mock_data_service: MagicMock) -> None:
    res = runner.invoke(cli, ["data", "update"])
    assert res.exit_code == 0
    assert "UPDATE REPORT" in res.output
    mock_data_service.update.assert_called_once_with(None)


def test_update_with_filters(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "update",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
        ],
    )
    assert res.exit_code == 0
    expected_key = DataKey(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
    )
    mock_data_service.update.assert_called_once_with(expected_key)


def test_update_instrument_without_provider_fails(
    runner: CliRunner,
) -> None:
    res = runner.invoke(
        cli, ["data", "update", "-i", "bybit.perpetual.btcusdt"]
    )
    assert res.exit_code != 0
    assert "without '--provider'" in res.output


def test_update_data_without_instrument_fails(runner: CliRunner) -> None:
    res = runner.invoke(
        cli, ["data", "update", "-p", "bybit", "-d", "bar_1h"]
    )
    assert res.exit_code != 0
    assert "without '--instrument'" in res.output


# delete ---------------------------------------------------------------------


def test_delete_specific_with_yes(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res = runner.invoke(
        cli,
        [
            "data",
            "delete",
            "-p",
            "bybit",
            "-i",
            "bybit.perpetual.btcusdt",
            "-d",
            "bar_1h",
            "-y",
            "2025",
            "--yes",
        ],
    )
    assert res.exit_code == 0
    assert "DELETE REPORT" in res.output
    expected_key = DataKey(
        Provider.BYBIT,
        InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
        MarketData.BAR_1H,
        Year(2025),
    )
    mock_data_service.delete.assert_called_once_with(expected_key)


def test_delete_specific_confirm_yes_and_abort(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res_abort = runner.invoke(
        cli, ["data", "delete", "-p", "bybit"], input="n\n"
    )
    assert res_abort.exit_code != 0
    mock_data_service.delete.assert_not_called()

    res_ok = runner.invoke(
        cli, ["data", "delete", "-p", "bybit"], input="y\n"
    )
    assert res_ok.exit_code == 0
    mock_data_service.delete.assert_called_once_with(DataKey(Provider.BYBIT))


def test_delete_all_providers_confirm_and_yes(
    runner: CliRunner, mock_data_service: MagicMock
) -> None:
    res_abort = runner.invoke(cli, ["data", "delete"], input="n\n")
    assert res_abort.exit_code != 0
    mock_data_service.delete.assert_not_called()

    res_ok = runner.invoke(cli, ["data", "delete", "--yes"])
    assert res_ok.exit_code == 0
    assert mock_data_service.delete.call_count == len(Provider)
    for item in Provider:
        mock_data_service.delete.assert_any_call(DataKey(item))


@pytest.mark.parametrize(
    ("args", "expected_msg"),
    [
        (
            ["-i", "bybit.perpetual.btcusdt"],
            "without '--provider'",
        ),
        (
            ["-p", "bybit", "-d", "bar_1h"],
            "without '--instrument'",
        ),
        (
            ["-p", "bybit", "-i", "bybit.perpetual.btcusdt", "-y", "2025"],
            "without '--data'",
        ),
    ],
)
def test_delete_invalid_option_combinations(
    runner: CliRunner, args: list[str], expected_msg: str
) -> None:
    res = runner.invoke(cli, ["data", "delete", *args, "--yes"])
    assert res.exit_code != 0
    assert expected_msg in res.output


# sync -----------------------------------------------------------------------


def test_sync_default_force_status(
    runner: CliRunner,
    mock_data_service: MagicMock,
    mock_manifest: MagicMock,
) -> None:
    res = runner.invoke(cli, ["data", "sync"])
    assert res.exit_code == 0
    assert "SYNC REPORT" in res.output
    mock_data_service.sync.assert_called_once_with(
        mock_manifest, force=False, status=False
    )

    res_force = runner.invoke(cli, ["data", "sync", "--force"])
    assert res_force.exit_code == 0
    mock_data_service.sync.assert_called_with(
        mock_manifest, force=True, status=False
    )

    res_status = runner.invoke(cli, ["data", "sync", "--status"])
    assert res_status.exit_code == 0
    mock_data_service.sync.assert_called_with(
        mock_manifest, force=False, status=True
    )


def test_sync_force_and_status(
    runner: CliRunner,
    mock_data_service: MagicMock,
    mock_manifest: MagicMock,
) -> None:
    res = runner.invoke(cli, ["data", "sync", "--force", "--status"])
    assert res.exit_code == 0
    mock_data_service.sync.assert_called_once_with(
        mock_manifest, force=True, status=True
    )


# prune ----------------------------------------------------------------------


def test_prune(
    runner: CliRunner,
    mock_data_service: MagicMock,
    mock_manifest: MagicMock,
) -> None:
    res = runner.invoke(cli, ["data", "prune"])
    assert res.exit_code == 0
    assert "PRUNE REPORT" in res.output
    mock_data_service.prune.assert_called_once_with(mock_manifest)
