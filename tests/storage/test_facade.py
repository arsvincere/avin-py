# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from avin.storage import facade as facade_mod
from avin.storage.facade import Storage
from avin.storage.instrument import InstrumentStorage
from avin.storage.market_data import MarketDataStorage


def test_instrument_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.instrument(tmp_path)

    assert isinstance(storage, InstrumentStorage)
    assert storage._root == tmp_path


def test_market_data_with_explicit_root(tmp_path: Path) -> None:
    storage = Storage.market_data(tmp_path)

    assert isinstance(storage, MarketDataStorage)
    assert storage._root == tmp_path


def test_instrument_uses_workspace_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ws_mock = MagicMock()
    ws_mock.dirs.instruments = tmp_path / "instruments"
    monkeypatch.setattr(facade_mod.Workspace, "get", lambda: ws_mock)

    storage = Storage.instrument()

    assert isinstance(storage, InstrumentStorage)
    assert storage._root == tmp_path / "instruments"


def test_market_data_uses_workspace_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    ws_mock = MagicMock()
    ws_mock.dirs.market_data = tmp_path / "market_data"
    monkeypatch.setattr(facade_mod.Workspace, "get", lambda: ws_mock)

    storage = Storage.market_data()

    assert isinstance(storage, MarketDataStorage)
    assert storage._root == tmp_path / "market_data"
