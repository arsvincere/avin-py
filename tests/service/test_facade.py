# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.service.analytics.service import AnalyticsService
from avin.service.data.service import DataService
from avin.service.facade import Service
from avin.service.instruments.service import InstrumentsService
from avin.service.watchlist.service import WatchlistService
from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.watchlist import WatchlistStorage
from avin.workspace.workspace import Workspace


def test_service_with_workspace_caches_subservices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = _make_workspace(tmp_path, monkeypatch)
    service = Service(ws)

    inst_first = service.instruments
    inst_second = service.instruments
    assert isinstance(inst_first, InstrumentsService)
    assert inst_first is inst_second

    data_first = service.data
    data_second = service.data
    assert isinstance(data_first, DataService)
    assert data_first is data_second
    assert data_first._instruments is inst_first

    analytics_first = service.analytics
    analytics_second = service.analytics
    assert isinstance(analytics_first, AnalyticsService)
    assert analytics_first is analytics_second

    watchlist_first = service.watchlist
    watchlist_second = service.watchlist
    assert isinstance(watchlist_first, WatchlistService)
    assert watchlist_first is watchlist_second


def test_service_with_explicit_storages(tmp_path: Path) -> None:
    inst_storage = InstrumentsStorage(tmp_path / "instruments")
    data_storage = DataStorage(tmp_path / "market_data")
    analytics_storage = AnalyticsStorage(tmp_path / "analytics")
    watchlist_storage = WatchlistStorage(tmp_path / "watchlist")

    service = Service(
        instruments_storage=inst_storage,
        data_storage=data_storage,
        analytics_storage=analytics_storage,
        watchlist_storage=watchlist_storage,
    )

    assert isinstance(service.instruments, InstrumentsService)
    assert service.instruments._storage is inst_storage
    assert isinstance(service.data, DataService)
    assert service.data._storage is data_storage
    assert isinstance(service.analytics, AnalyticsService)
    assert service.analytics._storage is analytics_storage
    assert isinstance(service.watchlist, WatchlistService)
    assert service.watchlist._storage is watchlist_storage


def test_service_invalid_init_raises(tmp_path: Path) -> None:
    with pytest.raises(
        ValueError, match="Either 'ws' or all storages must be provided"
    ):
        Service()

    with pytest.raises(
        ValueError, match="Either 'ws' or all storages must be provided"
    ):
        Service(instruments_storage=InstrumentsStorage(tmp_path))


def _make_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Workspace:
    Workspace._reset()
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir(parents=True)

    (tmp_path / "AVIN.toml").write_text(
        "[dirs]\n"
        'cfg = "cfg"\n'
        'log = "log"\n'
        'market_data = "market_data"\n'
        'instruments = "instruments"\n'
        'analytics = "analytics"\n'
        'watchlist = "watchlist"\n'
        'search = "search"\n'
        'test = "test"\n',
        encoding="utf-8",
    )
    (cfg_dir / "config.toml").write_text(
        "[default]\n"
        'data_provider = "bybit"\n'
        'watchlist = "default"\n'
        "bars_count = 500\n"
        "tick_days = 5\n"
        "[log]\n"
        'level = "off"\n'
        "history = 7\n",
        encoding="utf-8",
    )
    (cfg_dir / "data.toml").write_text("", encoding="utf-8")
    (cfg_dir / "secret.toml").write_text("", encoding="utf-8")

    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))
    ws = Workspace.get()
    Workspace._reset()
    return ws
