# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.service.instrument.result import (
    InstrumentCacheResult,
    InstrumentDeleteResult,
    InstrumentInfoResult,
    InstrumentPruneResult,
)
from avin.storage.instrument_key import InstrumentKey


def _instrument(
    provider: DataProvider = DataProvider.BYBIT,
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
    provider: DataProvider = DataProvider.BYBIT,
    exchange: Exchange = Exchange.BYBIT,
    category: Category = Category.PERPETUAL,
    iids: tuple[str, ...] = ("BYBIT.PERPETUAL.BTCUSDT",),
) -> InstrumentPack:
    items = [_instrument(provider, iid, iid.split(".")[-1]) for iid in iids]
    return InstrumentPack(provider, exchange, category, items)


# ── InstrumentCacheResult ──────────────────────────────────────────────────


def test_cache_result_valid_and_report() -> None:
    p1 = _pack(
        category=Category.CRYPTO,
        iids=("BYBIT.CRYPTO.BTCUSDT",),
    )
    p2 = _pack(
        category=Category.PERPETUAL,
        iids=("BYBIT.PERPETUAL.BTCUSDT", "BYBIT.PERPETUAL.ETHUSDT"),
    )
    res = InstrumentCacheResult(DataProvider.BYBIT, (p1, p2))

    assert res.total == 3
    report = res.report()
    assert "Exchange" in report
    assert "Crypto" in report
    assert "Perpetual" in report
    assert "Total cached:" in report
    assert "3" in report


@pytest.mark.parametrize(
    ("args", "exc_type", "match"),
    [
        (("bybit", (_pack(),)), TypeError, "Expected DataProvider"),
        ((DataProvider.BYBIT, [_pack()]), TypeError, "Expected tuple"),
        ((DataProvider.BYBIT, ()), ValueError, "packs cannot be empty"),
        (
            (DataProvider.BYBIT, ("not_a_pack",)),
            TypeError,
            "Expected InstrumentPack",
        ),
        (
            (
                DataProvider.BYBIT,
                (
                    _pack(
                        provider=DataProvider.TBANK,
                        exchange=Exchange.MOEX,
                        category=Category.SHARE,
                        iids=("MOEX.SHARE.SBER",),
                    ),
                ),
            ),
            ValueError,
            "Pack provider mismatch",
        ),
    ],
)
def test_cache_result_validation(
    args: tuple[object, object],
    exc_type: type[Exception],
    match: str,
) -> None:
    with pytest.raises(exc_type, match=match):
        InstrumentCacheResult(*args)  # type: ignore[arg-type]


# ── InstrumentInfoResult ───────────────────────────────────────────────────


def test_info_result_empty() -> None:
    res = InstrumentInfoResult(())

    assert res.is_empty
    assert res.total_count == 0
    assert res.total_size == 0
    assert res.report() == "No cached instruments found."


def test_info_result_valid_and_report() -> None:
    k1 = InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO)
    k2 = InstrumentKey(DataProvider.TBANK, Exchange.MOEX, Category.SHARE)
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
    ("items", "exc_type", "match"),
    [
        ([], TypeError, "Expected tuple"),
        ((("bybit", 10, 100),), TypeError, "Expected InstrumentKey"),
        (
            ((InstrumentKey(DataProvider.BYBIT), 10, 100),),
            ValueError,
            "Expected file InstrumentKey",
        ),
        (
            (
                (
                    InstrumentKey(
                        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
                    ),
                    True,
                    100,
                ),
            ),
            TypeError,
            "Expected int for 'count'",
        ),
        (
            (
                (
                    InstrumentKey(
                        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
                    ),
                    0,
                    100,
                ),
            ),
            ValueError,
            "'count' must be > 0",
        ),
        (
            (
                (
                    InstrumentKey(
                        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
                    ),
                    10,
                    False,
                ),
            ),
            TypeError,
            "Expected int for 'size'",
        ),
        (
            (
                (
                    InstrumentKey(
                        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
                    ),
                    10,
                    -1,
                ),
            ),
            ValueError,
            "'size' must be >= 0",
        ),
    ],
)
def test_info_result_validation(
    items: object,
    exc_type: type[Exception],
    match: str,
) -> None:
    with pytest.raises(exc_type, match=match):
        InstrumentInfoResult(items)  # type: ignore[arg-type]


# ── InstrumentPruneResult ──────────────────────────────────────────────────


def test_prune_result_empty() -> None:
    res = InstrumentPruneResult(())

    assert res.is_empty
    assert res.report() == "Nothing to prune."


def test_prune_result_non_empty() -> None:
    res = InstrumentPruneResult((DataProvider.BYBIT, DataProvider.TBANK))

    assert not res.is_empty
    assert res.report() == "Pruned cached instruments for: Bybit, T-Bank."


@pytest.mark.parametrize(
    ("removed", "exc_type", "match"),
    [
        ([DataProvider.BYBIT], TypeError, "Expected tuple"),
        (("bybit",), TypeError, "Expected DataProvider"),
    ],
)
def test_prune_result_validation(
    removed: object,
    exc_type: type[Exception],
    match: str,
) -> None:
    with pytest.raises(exc_type, match=match):
        InstrumentPruneResult(removed)  # type: ignore[arg-type]


# ── InstrumentDeleteResult ─────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        (True, "Deleted cached instruments for Bybit."),
        (False, "No cached instruments found for Bybit."),
    ],
)
def test_delete_result_report(deleted: bool, expected: str) -> None:
    res = InstrumentDeleteResult(DataProvider.BYBIT, deleted)
    assert res.report() == expected


@pytest.mark.parametrize(
    ("args", "match"),
    [
        (("bybit", True), "Expected DataProvider"),
        ((DataProvider.BYBIT, 1), "Expected bool for 'deleted'"),
    ],
)
def test_delete_result_validation(
    args: tuple[object, object], match: str
) -> None:
    with pytest.raises(TypeError, match=match):
        InstrumentDeleteResult(*args)  # type: ignore[arg-type]
