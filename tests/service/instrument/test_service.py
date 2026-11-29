# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import avin.service.instruments.service as service_mod
import pytest
from avin.data.bybit.facade import BybitProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.service.instruments.service import InstrumentsService
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey


@pytest.fixture(autouse=True)
def _clear_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(service_mod, "_cache", {})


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
    items: list[InstrumentInfo] | None = None,
) -> InstrumentPack:
    if items is None:
        items = [_instrument(provider)]
    return InstrumentPack(provider, exchange, category, items)


# ── cache ──────────────────────────────────────────────────────────────────


def test_cache_bybit_saves_and_populates_memory_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    crypto = _pack(
        category=Category.CRYPTO,
        items=[_instrument(iid="BYBIT.CRYPTO.BTCUSDT", name="Bitcoin Spot")],
    )
    perp = _pack(
        category=Category.PERPETUAL,
        items=[
            _instrument(iid="BYBIT.PERPETUAL.BTCUSDT", name="Bitcoin Perp"),
            _instrument(iid="BYBIT.PERPETUAL.ETHUSDT", name="Ethereum Perp"),
        ],
    )
    monkeypatch.setattr(
        BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: [crypto, perp]),
    )

    storage = InstrumentsStorage(tmp_path)
    service = InstrumentsService(storage)
    res = service.cache(Provider.BYBIT)

    assert res.provider is Provider.BYBIT
    assert res.total == 3
    assert storage.is_exist(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.CRYPTO)
    )
    assert storage.is_exist(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    )

    monkeypatch.setattr(
        storage,
        "load",
        lambda key: (_ for _ in ()).throw(AssertionError("Disk hit")),
    )
    info = service.get_instrument(
        Provider.BYBIT, InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT")
    )
    assert info.name == "Ethereum Perp"


@pytest.mark.parametrize("provider", [Provider.TBANK, Provider.MOEXALGO])
def test_cache_unimplemented_providers_raise(
    tmp_path: Path, provider: Provider
) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(NotImplementedError):
        service.cache(provider)


def test_cache_invalid_provider_type(tmp_path: Path) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match="Expected DataProvider"):
        service.cache("bybit")  # type: ignore[arg-type]


# ── delete & prune ─────────────────────────────────────────────────────────


def test_delete_existing_and_missing_evicts_memory_cache(
    tmp_path: Path,
) -> None:
    storage = InstrumentsStorage(tmp_path)
    key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    btc = _instrument()
    storage.save(key, [btc])

    service = InstrumentsService(storage)
    assert service.get_instrument(Provider.BYBIT, btc.iid) == btc
    assert key in service_mod._cache

    res = service.delete(Provider.BYBIT)
    assert res.deleted is True
    assert not storage.is_exist(key)
    assert key not in service_mod._cache

    res_again = service.delete(Provider.BYBIT)
    assert res_again.deleted is False


def test_delete_invalid_type(tmp_path: Path) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match="Expected DataProvider"):
        service.delete("bybit")  # type: ignore[arg-type]


def test_prune_removes_disallowed_and_evicts_cache(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    bybit_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    tbank_key = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    sber = _instrument(Provider.TBANK, "MOEX.SHARE.SBER", "Sberbank")
    storage.save(bybit_key, [_instrument()])
    storage.save(tbank_key, [sber])

    service = InstrumentsService(storage)
    service.get_instrument(Provider.TBANK, sber.iid)
    assert tbank_key in service_mod._cache

    res = service.prune([Provider.BYBIT])
    assert res.removed == (Provider.TBANK,)
    assert storage.is_exist(bybit_key)
    assert not storage.is_exist(tbank_key)
    assert tbank_key not in service_mod._cache

    res_noop = service.prune([Provider.BYBIT])
    assert res_noop.is_empty


def test_prune_invalid_provider_in_iterable(tmp_path: Path) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match="Expected DataProvider"):
        service.prune(["bybit"])  # type: ignore[list-item]


# ── info ───────────────────────────────────────────────────────────────────


def test_info_empty_and_populated(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    service = InstrumentsService(storage)

    assert service.info().is_empty

    k1 = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.CRYPTO)
    k2 = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    storage.save(k1, [_instrument(iid="BYBIT.CRYPTO.BTCUSDT")])
    storage.save(
        k2,
        [
            _instrument(Provider.TBANK, "MOEX.SHARE.SBER", "Sber"),
            _instrument(Provider.TBANK, "MOEX.SHARE.GAZP", "Gazprom"),
        ],
    )

    info_res = service.info()
    assert not info_res.is_empty
    assert info_res.total_count == 3
    assert info_res.total_size == storage.size(k1) + storage.size(k2)


# ── get_instrument ─────────────────────────────────────────────────────────


def test_get_instrument_success_and_errors(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL)
    btc = _instrument()
    storage.save(key, [btc])

    service = InstrumentsService(storage)
    assert service.get_instrument(Provider.BYBIT, btc.iid) == btc

    with pytest.raises(LookupError, match="not found"):
        service.get_instrument(
            Provider.BYBIT,
            InstrumentId.parse("BYBIT.PERPETUAL.UNKNOWN"),
        )

    with pytest.raises(FileNotFoundError):
        service.get_instrument(
            Provider.BYBIT,
            InstrumentId.parse("BYBIT.CRYPTO.BTCUSDT"),
        )


@pytest.mark.parametrize(
    ("args", "match"),
    [
        (
            ("bybit", InstrumentId.parse("BYBIT.CRYPTO.BTCUSDT")),
            "Expected DataProvider",
        ),
        (
            (Provider.BYBIT, "BYBIT.CRYPTO.BTCUSDT"),
            "Expected InstrumentId",
        ),
    ],
)
def test_get_instrument_invalid_types(
    tmp_path: Path, args: tuple[object, object], match: str
) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match=match):
        service.get_instrument(*args)  # type: ignore[arg-type]


# ── get_list ───────────────────────────────────────────────────────────────


def test_get_list_filters_and_missing_raises(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    crypto_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    perp_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    btc_spot = _instrument(iid="BYBIT.CRYPTO.BTCUSDT")
    btc_perp = _instrument(iid="BYBIT.PERPETUAL.BTCUSDT")
    storage.save(crypto_key, [btc_spot])
    storage.save(perp_key, [btc_perp])

    service = InstrumentsService(storage)
    assert service.get_list(Provider.BYBIT) == [btc_spot, btc_perp]
    assert service.get_list(
        Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    ) == [btc_perp]

    with pytest.raises(
        FileNotFoundError, match="No cached instruments found"
    ):
        service.get_list(Provider.TBANK)

    with pytest.raises(FileNotFoundError):
        service.get_list(Provider.BYBIT, Exchange.BYBIT, Category.FUTURE)


# ── search ─────────────────────────────────────────────────────────────────


def test_search_ranking_and_filters(tmp_path: Path) -> None:
    storage = InstrumentsStorage(tmp_path)
    tbank_key = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    bybit_key = InstrumentsKey(
        Provider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    name_match = _instrument(
        Provider.TBANK, "MOEX.SHARE.SBER", "Wrapped BTC ETF"
    )
    id_match = _instrument(Provider.BYBIT, "BYBIT.CRYPTO.BTCUSDT", "Bitcoin")
    other = _instrument(Provider.TBANK, "MOEX.SHARE.GAZP", "Gazprom")

    storage.save(tbank_key, [name_match, other])
    storage.save(bybit_key, [id_match])

    service = InstrumentsService(storage)

    assert service.search("  BTC ") == [id_match, name_match]
    assert service.search(
        "", provider=Provider.TBANK, category=Category.SHARE
    ) == [name_match, other]
    assert service.search("nonexistent") == []


@pytest.mark.parametrize(
    ("kwargs", "match"),
    [
        ({"query": 123}, "Expected str"),
        ({"provider": "bybit"}, "Expected DataProvider"),
        ({"exchange": "bybit"}, "Expected Exchange"),
        ({"category": "crypto"}, "Expected Category"),
    ],
)
def test_search_invalid_types(
    tmp_path: Path, kwargs: dict[str, object], match: str
) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match=match):
        service.search(**kwargs)  # type: ignore[arg-type]


# --


def test_init_invalid_storage_type() -> None:
    with pytest.raises(TypeError, match="Expected InstrumentsStorage"):
        InstrumentsService("bad")  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("args", "match"),
    [
        (("bybit",), "Expected DataProvider"),
        ((Provider.BYBIT, "bybit"), "Expected Exchange"),
        ((Provider.BYBIT, Exchange.BYBIT, "crypto"), "Expected Category"),
    ],
)
def test_get_list_invalid_types(
    tmp_path: Path, args: tuple[object, ...], match: str
) -> None:
    service = InstrumentsService(InstrumentsStorage(tmp_path))

    with pytest.raises(TypeError, match=match):
        service.get_list(*args)  # type: ignore[arg-type]
