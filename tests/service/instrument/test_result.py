# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.service.instruments.result import (
    InstrumentCacheResult,
    InstrumentDeleteResult,
    InstrumentInfoResult,
    InstrumentPruneResult,
)
from avin.storage.instruments_key import InstrumentsKey


def _instrument(
    provider: Provider = Provider.BYBIT,
    iid: str = "BYBIT.PERPETUAL.BTCUSDT",
    name: str = "BTCUSDT",
) -> InstrumentInfo:
    return InstrumentInfo(
        provider=provider,
        iid=InstrumentId.parse(iid),
        name=name,
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={"symbol": name},
    )


def _pack(
    provider: Provider = Provider.BYBIT,
    exchange: Exchange = Exchange.BYBIT,
    category: Category = Category.PERPETUAL,
    iids: tuple[str, ...] = ("BYBIT.PERPETUAL.BTCUSDT",),
) -> InstrumentPack:
    items = [_instrument(provider, iid, iid.split(".")[-1]) for iid in iids]
    return InstrumentPack(provider, exchange, category, items)


# ── InstrumentCacheResult ──────────────────────────────────────────────────


def test_cache_result_valid_and_report() -> None:
    p1 = _pack(
        category=Category.SPOT,
        iids=("BYBIT.SPOT.BTCUSDT",),
    )
    p2 = _pack(
        category=Category.PERPETUAL,
        iids=("BYBIT.PERPETUAL.BTCUSDT", "BYBIT.PERPETUAL.ETHUSDT"),
    )
    res = InstrumentCacheResult(Provider.BYBIT, (p1, p2))

    assert res.total == 3
    report = res.report()
    assert "Exchange" in report
    assert "Spot" in report
    assert "Perpetual" in report
    assert "Total cached:" in report
    assert "3" in report


@pytest.mark.parametrize(
    ("args", "match"),
    [
        ((Provider.BYBIT, ()), "packs cannot be empty"),
        (
            (
                Provider.BYBIT,
                (
                    _pack(
                        provider=Provider.TBANK,
                        exchange=Exchange.MOEX,
                        category=Category.SHARE,
                        iids=("MOEX.SHARE.SBER",),
                    ),
                ),
            ),
            "Pack provider mismatch",
        ),
    ],
)
def test_cache_result_validation(
    args: tuple[Provider, tuple[InstrumentPack, ...]],
    match: str,
) -> None:
    with pytest.raises(ValueError, match=match):
        InstrumentCacheResult(*args)


# ── InstrumentInfoResult ───────────────────────────────────────────────────


def test_info_result_empty() -> None:
    res = InstrumentInfoResult(())

    assert res.is_empty
    assert res.total_count == 0
    assert res.total_size == 0
    assert res.report() == "No cached instruments found."


def test_info_result_valid_and_report() -> None:
    k1 = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    k2 = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    res = InstrumentInfoResult(((k1, 500, 1024), (k2, 1000, 2048)))

    assert not res.is_empty
    assert res.total_count == 1500
    assert res.total_size == 3072

    report = res.report()
    assert "Provider" in report
    assert "Bybit" in report
    assert "T-Bank" in report
    assert "1 500 (3.0 KB)" in report


@pytest.mark.parametrize(
    ("items", "match"),
    [
        (
            ((InstrumentsKey(Provider.BYBIT), 10, 100),),
            "Expected file InstrumentsKey",
        ),
        (
            (
                (
                    InstrumentsKey(
                        Provider.BYBIT, Exchange.BYBIT, Category.SPOT
                    ),
                    0,
                    100,
                ),
            ),
            "'count' must be > 0",
        ),
        (
            (
                (
                    InstrumentsKey(
                        Provider.BYBIT, Exchange.BYBIT, Category.SPOT
                    ),
                    10,
                    -1,
                ),
            ),
            "'size' must be >= 0",
        ),
    ],
)
def test_info_result_validation(
    items: tuple[tuple[InstrumentsKey, int, int], ...],
    match: str,
) -> None:
    with pytest.raises(ValueError, match=match):
        InstrumentInfoResult(items)


# ── InstrumentPruneResult ──────────────────────────────────────────────────


def test_prune_result_empty() -> None:
    res = InstrumentPruneResult(())

    assert res.is_empty
    assert res.report() == "Nothing to prune."


def test_prune_result_non_empty() -> None:
    res = InstrumentPruneResult((Provider.BYBIT, Provider.TBANK))

    assert not res.is_empty
    assert res.report() == "Pruned cached instruments for: Bybit, T-Bank."


# ── InstrumentDeleteResult ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        (True, "Deleted cached instruments for Bybit."),
        (False, "No cached instruments found for Bybit."),
    ],
)
def test_delete_result_report(deleted: bool, expected: str) -> None:
    res = InstrumentDeleteResult(Provider.BYBIT, deleted)
    assert res.report() == expected
