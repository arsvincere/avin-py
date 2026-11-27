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
from avin.service import facade as facade_mod
from avin.service.data.service import DataService
from avin.service.facade import Service
from avin.service.instrument.service import InstrumentService
from avin.storage.instrument import InstrumentStorage
from avin.storage.market_data import MarketDataStorage


def test_service_instrument_with_explicit_storage(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    service = Service.instrument(storage)

    assert isinstance(service, InstrumentService)
    assert service._storage is storage


def test_service_instrument_uses_default_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws_mock = MagicMock()
    ws_mock.dirs.instruments = tmp_path / "instruments"
    monkeypatch.setattr(facade_mod.Workspace, "get", lambda: ws_mock)

    service = Service.instrument()

    assert isinstance(service, InstrumentService)
    assert service._storage._root == tmp_path / "instruments"


def test_service_data_with_explicit_dependencies(tmp_path: Path) -> None:
    md_storage = MarketDataStorage(tmp_path / "market_data")
    inst_service = InstrumentService(InstrumentStorage(tmp_path / "inst"))

    service = Service.data(md_storage, inst_service)

    assert isinstance(service, DataService)
    assert service._storage is md_storage
    assert service._instrument_service is inst_service


def test_service_data_uses_default_dependencies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ws_mock = MagicMock()
    ws_mock.dirs.instruments = tmp_path / "instruments"
    ws_mock.dirs.market_data = tmp_path / "market_data"
    monkeypatch.setattr(facade_mod.Workspace, "get", lambda: ws_mock)

    service = Service.data()

    assert isinstance(service, DataService)
    assert service._storage._root == tmp_path / "market_data"
    assert service._instrument_service._storage._root == (
        tmp_path / "instruments"
    )
