# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.service.facade import Service
from avin.service.instrument.service import InstrumentService
from avin.storage.facade import Storage
from avin.storage.instrument import InstrumentStorage


def test_service_instrument_with_explicit_storage(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    service = Service.instrument(storage)

    assert isinstance(service, InstrumentService)
    assert service._storage is storage


def test_service_instrument_uses_default_storage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    default_storage = InstrumentStorage(tmp_path)
    monkeypatch.setattr(
        Storage, "instrument", classmethod(lambda cls: default_storage)
    )

    service = Service.instrument()

    assert isinstance(service, InstrumentService)
    assert service._storage is default_storage
