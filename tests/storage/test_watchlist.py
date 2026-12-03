# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.storage.watchlist import WatchlistStorage


def test_watchlist_storage_crud_and_names_sorting(tmp_path: Path) -> None:
    storage = WatchlistStorage(tmp_path / "watchlist")

    # Root directory does not exist yet
    assert storage.names() == []
    assert not storage.is_exist("crypto")

    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    sber = InstrumentId.parse("MOEX.SHARE.SBER")

    storage.save(Watchlist("stocks", [sber]))
    storage.save(Watchlist("crypto", [btc, sber]))

    assert storage.is_exist("crypto")
    assert storage.names() == ["crypto", "stocks"]

    loaded = storage.load("crypto")
    assert loaded.name == "crypto"
    assert loaded.iids == [btc, sber]

    # Deleting missing watchlist is a safe no-op
    storage.delete("unknown")

    storage.delete("crypto")
    assert not storage.is_exist("crypto")
    assert storage.names() == ["stocks"]


def test_watchlist_storage_errors(tmp_path: Path) -> None:
    storage = WatchlistStorage(tmp_path)

    with pytest.raises(FileNotFoundError, match="Watchlist file not found"):
        storage.load("missing")

    for bad_name in ("", "   ", "sub/name", "sub\\name"):
        with pytest.raises(ValueError):
            storage.is_exist(bad_name)
