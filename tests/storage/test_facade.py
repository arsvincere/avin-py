# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.facade import Storage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.watchlist import WatchlistStorage


def test_instrument_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.instrument(tmp_path)

    assert isinstance(storage, InstrumentsStorage)
    assert storage._root == tmp_path


def test_market_data_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.market_data(tmp_path)

    assert isinstance(storage, DataStorage)
    assert storage._root == tmp_path


def test_analytics_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.analytics(tmp_path)

    assert isinstance(storage, AnalyticsStorage)
    assert storage._root == tmp_path


def test_watchlist_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.watchlist(tmp_path)

    assert isinstance(storage, WatchlistStorage)
    assert storage._root == tmp_path
