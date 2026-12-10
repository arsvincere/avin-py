# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.sdk.context import Context
from avin.sdk.watchlist import WatchlistManager


def test_watchlist_api_lifecycle(tmp_ctx: Context) -> None:
    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

    assert WatchlistManager.names() == []
    assert not WatchlistManager.is_exist("crypto")

    wl = WatchlistManager.new("crypto", ["BYBIT.SPOT.BTCUSDT", btc])
    assert wl.name == "crypto"
    assert len(wl) == 2
    assert btc in wl

    WatchlistManager.save(wl)
    assert WatchlistManager.is_exist("crypto")
    assert WatchlistManager.names() == ["crypto"]

    loaded = WatchlistManager.load("crypto")
    assert isinstance(loaded, Watchlist)
    assert loaded.name == "crypto"
    assert loaded.iids == wl.iids

    loaded.add(InstrumentId.parse("MOEX.SHARE.SBER"))
    WatchlistManager.save(loaded)
    assert len(WatchlistManager.load("crypto")) == 3

    WatchlistManager.delete("crypto")
    assert not WatchlistManager.is_exist("crypto")
    assert WatchlistManager.names() == []


def test_watchlist_api_invalid_item_type_raises(tmp_ctx: Context) -> None:
    with pytest.raises(TypeError, match="Expected str or InstrumentId"):
        WatchlistManager.new("bad", [123])  # type: ignore[list-item]
