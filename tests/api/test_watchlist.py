# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.sdk.watchlist import Watchlist
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.context import Context


def test_watchlist_api_lifecycle(tmp_ctx: Context) -> None:
    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")

    assert Watchlist.names() == []
    assert not Watchlist.is_exist("crypto")

    wl = Watchlist("crypto", ["BYBIT.SPOT.BTCUSDT", btc])
    assert wl.name == "crypto"
    assert len(wl) == 2
    assert btc in wl

    Watchlist.save(wl)
    assert Watchlist.is_exist("crypto")
    assert Watchlist.names() == ["crypto"]

    loaded = Watchlist.load("crypto")
    assert isinstance(loaded, Watchlist)
    assert loaded.name == "crypto"
    assert loaded.iids == wl.iids

    loaded.add(InstrumentId.parse("MOEX.SHARE.SBER"))
    Watchlist.save(loaded)
    assert len(Watchlist.load("crypto")) == 3

    Watchlist.delete("crypto")
    assert not Watchlist.is_exist("crypto")
    assert Watchlist.names() == []


def test_watchlist_api_invalid_item_type_raises(tmp_ctx: Context) -> None:
    with pytest.raises(TypeError, match="Expected str or InstrumentId"):
        Watchlist("bad", [123])  # type: ignore[list-item]
