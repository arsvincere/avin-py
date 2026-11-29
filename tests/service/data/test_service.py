# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import avin.service.data.service as service_mod
import pytest
from avin.domain.chart.bar import Bar
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year
from avin.service.data.df import bars_to_df
from avin.service.data.service import DataService
from avin.service.instruments.service import InstrumentsService
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey
from avin.storage.instruments import InstrumentsStorage
from avin.workspace.data_toml import DataToml
from tests._dataset import btcusdt


@pytest.fixture
def storage(tmp_path: Path) -> DataStorage:
    return DataStorage(tmp_path / "data")


@pytest.fixture
def instruments_service(tmp_path: Path) -> InstrumentsService:
    return InstrumentsService(InstrumentsStorage(tmp_path / "instruments"))


@pytest.fixture
def service(
    storage: DataStorage, instruments_service: InstrumentsService
) -> DataService:
    return DataService(storage, instruments_service)


def _save_dummy_bar(storage: DataStorage, key: DataKey) -> None:
    bar = Bar(
        Time.from_str("2025-01-10 10:00"), 100.0, 105.0, 95.0, 102.0, 1.0
    )
    storage.save_file(key, bars_to_df([bar]))


# __init__ -------------------------------------------------------------------


def test_init_validation(
    storage: DataStorage, instruments_service: InstrumentsService
) -> None:
    with pytest.raises(TypeError, match="Expected DataStorage"):
        DataService("bad", instruments_service)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected InstrumentsService"):
        DataService(storage, "bad")  # type: ignore[arg-type]


# info -----------------------------------------------------------------------


def test_info(storage: DataStorage, service: DataService) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    k1 = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    _save_dummy_bar(storage, k1)

    res_all = service.info()
    assert res_all.total_files == 1
    assert res_all.items[0][0] == k1

    res_bybit = service.info(Provider.BYBIT)
    assert res_bybit.total_files == 1

    res_tbank = service.info(Provider.TBANK)
    assert res_tbank.is_empty

    with pytest.raises(TypeError, match="Expected Provider"):
        service.info("bybit")  # type: ignore[arg-type]


# download -------------------------------------------------------------------


def test_download_delegates_and_validates(
    service: DataService, monkeypatch: pytest.MonkeyPatch
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    expected = MagicMock()
    mock_dl = MagicMock()
    mock_dl.download.return_value = expected
    monkeypatch.setattr(service_mod, "DataDownloader", lambda s, i: mock_dl)

    res = service.download(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    assert res is expected
    mock_dl.download.assert_called_once_with(
        Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025)
    )

    with pytest.raises(TypeError, match="Expected Provider"):
        service.download("bybit", iid, MarketData.BAR_1H)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected InstrumentId"):
        service.download(Provider.BYBIT, "bad", MarketData.BAR_1H)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected MarketData"):
        service.download(Provider.BYBIT, iid, "bar_1h")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected Year"):
        service.download(Provider.BYBIT, iid, MarketData.BAR_1H, 2025)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="does not support"):
        service.download(Provider.BYBIT, iid, MarketData.TICK)


# convert --------------------------------------------------------------------


def test_convert_delegates_and_validates(
    service: DataService, monkeypatch: pytest.MonkeyPatch
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    expected = MagicMock()
    mock_conv = MagicMock()
    mock_conv.convert.return_value = expected
    monkeypatch.setattr(service_mod, "DataConverter", lambda s, i: mock_conv)

    res = service.convert(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)
    )
    assert res is expected
    mock_conv.convert.assert_called_once_with(
        Provider.BYBIT, iid, MarketData.BAR_1M, MarketData.BAR_5M, Year(2025)
    )

    with pytest.raises(TypeError, match="Expected Provider"):
        service.convert("bybit", iid, MarketData.BAR_1M, MarketData.BAR_5M)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected InstrumentId"):
        service.convert(
            Provider.BYBIT,
            "bad",  # type: ignore[arg-type]
            MarketData.BAR_1M,
            MarketData.BAR_5M,
        )
    with pytest.raises(TypeError, match="Expected MarketData"):
        service.convert(Provider.BYBIT, iid, "bar_1m", MarketData.BAR_5M)  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected MarketData"):
        service.convert(Provider.BYBIT, iid, MarketData.BAR_1M, "bar_5m")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected Year"):
        service.convert(
            Provider.BYBIT,
            iid,
            MarketData.BAR_1M,
            MarketData.BAR_5M,
            2025,  # type: ignore[arg-type]
        )


# update ---------------------------------------------------------------------


def test_update_delegates_and_validates(
    service: DataService, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = MagicMock()
    mock_upd = MagicMock()
    mock_upd.update.return_value = expected
    monkeypatch.setattr(service_mod, "DataUpdater", lambda s, i: mock_upd)

    prefix = DataKey(Provider.BYBIT)
    res = service.update(prefix)
    assert res is expected
    mock_upd.update.assert_called_once_with(prefix)

    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    file_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))

    with pytest.raises(TypeError, match="Expected DataKey"):
        service.update("bybit")  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="Expected directory DataKey"):
        service.update(file_key)


# delete ---------------------------------------------------------------------


def test_delete(storage: DataStorage, service: DataService) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))

    res_missing = service.delete(key)
    assert res_missing.deleted is False

    _save_dummy_bar(storage, key)
    res_deleted = service.delete(key)
    assert res_deleted.deleted is True
    assert not storage.is_exist(key)

    with pytest.raises(TypeError, match="Expected DataKey"):
        service.delete("bad")  # type: ignore[arg-type]


# sync -----------------------------------------------------------------------


def test_sync_delegates_and_validates(
    tmp_path: Path, service: DataService, monkeypatch: pytest.MonkeyPatch
) -> None:
    toml_path = tmp_path / "data.toml"
    toml_path.write_text("", encoding="utf-8")
    manifest = DataToml(toml_path)

    expected = MagicMock()
    mock_syncer = MagicMock()
    mock_syncer.sync.return_value = expected
    monkeypatch.setattr(service_mod, "DataSyncer", lambda s, i: mock_syncer)

    res = service.sync(manifest, force=True, status=False)
    assert res is expected
    mock_syncer.sync.assert_called_once_with(manifest, True, False)

    with pytest.raises(TypeError, match="Expected DataToml"):
        service.sync("bad")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected bool for 'force'"):
        service.sync(manifest, force="yes")  # type: ignore[arg-type]
    with pytest.raises(TypeError, match="Expected bool for 'status'"):
        service.sync(manifest, status="yes")  # type: ignore[arg-type]


# prune ----------------------------------------------------------------------


def test_prune(
    tmp_path: Path, storage: DataStorage, service: DataService
) -> None:
    iid = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    allowed_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2025))
    stale_key = DataKey(Provider.BYBIT, iid, MarketData.BAR_1H, Year(2020))
    _save_dummy_bar(storage, allowed_key)
    _save_dummy_bar(storage, stale_key)

    toml_path = tmp_path / "data.toml"
    toml_path.write_text(
        """
[bybit]
instruments = ["BYBIT.PERPETUAL.BTCUSDT"]

[bybit.download]
bars_first_year = 2025
data = ["bar_1h"]
""",
        encoding="utf-8",
    )
    manifest = DataToml(toml_path)

    res = service.prune(manifest)
    assert res.total_files == 1
    assert res.removed[0][0] == stale_key
    assert storage.is_exist(allowed_key)
    assert not storage.is_exist(stale_key)

    with pytest.raises(TypeError, match="Expected DataToml"):
        service.prune("bad")  # type: ignore[arg-type]


# load -----------------------------------------------------------------------


def test_load_df_and_bars_last(
    storage: DataStorage, service: DataService
) -> None:
    key = DataKey(
        Provider.BYBIT,
        btcusdt.PERPETUAL_IID,
        MarketData.BAR_1H,
        Year(2025),
    )
    storage.save_file(key, btcusdt.df(TimeFrame.H1))

    df = service.load_df_last(
        btcusdt.PERPETUAL_INFO, MarketData.BAR_1H, count=10
    )
    assert len(df) == 10

    bars = service.load_bars_last(
        btcusdt.PERPETUAL_INFO, TimeFrame.H1, count=10
    )
    assert len(bars) == 10
    assert isinstance(bars[0], Bar)


def test_load_df_and_bars_range_and_errors(
    storage: DataStorage, service: DataService
) -> None:
    key = DataKey(
        Provider.BYBIT,
        btcusdt.PERPETUAL_IID,
        MarketData.BAR_1H,
        Year(2025),
    )
    storage.save_file(key, btcusdt.df(TimeFrame.H1))

    tr = TimeRange(
        Time.from_str("2025-06-02 00:00"),
        Time.from_str("2025-06-02 12:00"),
    )
    df = service.load_df_range(btcusdt.PERPETUAL_INFO, MarketData.BAR_1H, tr)
    assert len(df) == 12

    bars = service.load_bars_range(btcusdt.PERPETUAL_INFO, TimeFrame.H1, tr)
    assert len(bars) == 12

    empty_tr = TimeRange(
        Time.from_str("2025-01-01 00:00"),
        Time.from_str("2025-01-02 00:00"),
    )
    with pytest.raises(LookupError, match="No data found"):
        service.load_df_range(
            btcusdt.PERPETUAL_INFO, MarketData.BAR_1H, empty_tr
        )

    with pytest.raises(TypeError, match="Expected InstrumentInfo"):
        service.load_df_last("bad", MarketData.BAR_1H, 5)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected MarketData"):
        service.load_df_last(btcusdt.PERPETUAL_INFO, "bar_1h", 5)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected InstrumentInfo"):
        service.load_df_range("bad", MarketData.BAR_1H, tr)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected MarketData"):
        service.load_df_range(btcusdt.PERPETUAL_INFO, "bar_1h", tr)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        service.load_bars_last(btcusdt.PERPETUAL_INFO, "1h", 5)  # type: ignore[arg-type]

    with pytest.raises(TypeError, match="Expected TimeFrame"):
        service.load_bars_range(btcusdt.PERPETUAL_INFO, "1h", tr)  # type: ignore[arg-type]
