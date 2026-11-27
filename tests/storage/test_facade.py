# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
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


def test_instrument_invalid_root_raises() -> None:
    with pytest.raises(TypeError, match="Expected Path"):
        Storage.instrument("invalid")  # type: ignore[arg-type]


def test_market_data_invalid_root_raises() -> None:
    with pytest.raises(TypeError, match="Expected Path"):
        Storage.market_data("invalid")  # type: ignore[arg-type]
