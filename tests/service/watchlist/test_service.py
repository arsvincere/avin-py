# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist
from avin.service.watchlist.service import WatchlistService
from avin.storage.watchlist import WatchlistStorage


def test_watchlist_service_crud(tmp_path: Path) -> None:
    service = WatchlistService(WatchlistStorage(tmp_path))
    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    eth = InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT")

    assert service.names() == []
    assert not service.is_exist("crypto")

    wl = Watchlist("crypto", [btc])
    service.save(wl)

    assert service.is_exist("crypto")
    assert service.names() == ["crypto"]

    loaded = service.load("crypto")
    assert loaded.name == "crypto"
    assert loaded.iids == [btc]

    loaded.add(eth)
    service.save(loaded)
    assert service.load("crypto").iids == [btc, eth]

    service.delete("crypto")
    assert not service.is_exist("crypto")
    assert service.names() == []
