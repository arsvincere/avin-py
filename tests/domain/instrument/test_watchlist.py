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


class _FakeWatchlistService:
    def __init__(self) -> None:
        self.saved: list[Watchlist] = []
        self.deleted: list[str] = []

    def save(self, wl: Watchlist) -> None:
        self.saved.append(wl)

    def delete(self, name: str) -> None:
        self.deleted.append(name)


def test_watchlist_creation_and_collection_operations() -> None:
    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    eth = InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT")
    sber = InstrumentId.parse("MOEX.SHARE.SBER")

    wl = Watchlist("  crypto  ", [btc, eth])

    assert wl.name == "crypto"
    assert str(wl) == "crypto"
    assert wl.iids == [btc, eth]
    assert len(wl) == 2
    assert list(wl) == [btc, eth]
    assert btc in wl
    assert sber not in wl

    wl.add(sber)
    assert wl.iids == [btc, eth, sber]

    wl.remove(eth)
    assert wl.iids == [btc, sber]

    wl.clear()
    assert len(wl) == 0
    assert wl.iids == []


@pytest.mark.parametrize(
    ("bad_name", "match"),
    [
        ("", "Watchlist name cannot be empty"),
        ("   \t\n ", "Watchlist name cannot be empty"),
        ("dir/crypto", "cannot contain path separators"),
        ("dir\\crypto", "cannot contain path separators"),
    ],
)
def test_watchlist_invalid_name_raises(bad_name: str, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        Watchlist(bad_name, [])


def test_watchlist_save_and_delete_with_service() -> None:
    btc = InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")
    service = _FakeWatchlistService()
    wl = Watchlist("crypto", [btc], service=service)

    wl.save()
    assert service.saved == [wl]

    wl.delete()
    assert service.deleted == ["crypto"]


def test_watchlist_save_and_delete_without_service_raise() -> None:
    wl = Watchlist("crypto", [])

    with pytest.raises(RuntimeError, match="Service is not attached"):
        wl.save()

    with pytest.raises(RuntimeError, match="Service is not attached"):
        wl.delete()
