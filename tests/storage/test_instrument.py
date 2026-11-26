# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.storage.instrument import InstrumentStorage
from avin.storage.instrument_key import InstrumentKey


def _instrument(
    iid: str = "BYBIT.PERPETUAL.BTCUSDT",
    name: str = "BTCUSDT",
) -> InstrumentInfo:
    return InstrumentInfo(
        provider=DataProvider.BYBIT,
        iid=InstrumentId.parse(iid),
        name=name,
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={"symbol": name},
    )


def test_save_load_and_is_exist(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    items = [
        _instrument("BYBIT.PERPETUAL.BTCUSDT", "BTCUSDT"),
        _instrument("BYBIT.PERPETUAL.ETHUSDT", "ETHUSDT"),
    ]

    assert not storage.is_exist(key)

    storage.save(key, items)

    assert storage.is_exist(key)
    assert storage.is_exist(InstrumentKey(DataProvider.BYBIT))
    assert storage.load(key) == items


def test_save_requires_file_key(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    dir_key = InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT)

    with pytest.raises(ValueError, match="Expected file key"):
        storage.save(dir_key, [_instrument()])


def test_save_empty_instruments_raises(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )

    with pytest.raises(ValueError, match="Cannot save empty instruments"):
        storage.save(key, [])


def test_load_requires_file_key(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    dir_key = InstrumentKey(DataProvider.BYBIT)

    with pytest.raises(ValueError, match="Expected file key"):
        storage.load(dir_key)


def test_load_missing_file_raises(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    key = InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO)

    with pytest.raises(FileNotFoundError, match="Instruments file not found"):
        storage.load(key)


def test_keys_empty_storage_and_missing_prefix(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)

    assert storage.keys() == []
    assert storage.keys(InstrumentKey(DataProvider.BYBIT)) == []


def test_keys_returns_sorted_keys_and_filters_by_prefix(
    tmp_path: Path,
) -> None:
    storage = InstrumentStorage(tmp_path)
    bybit_perp = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    bybit_crypto = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    tbank_share = InstrumentKey(
        DataProvider.TBANK, Exchange.MOEX, Category.SHARE
    )

    storage.save(bybit_perp, [_instrument("BYBIT.PERPETUAL.BTCUSDT")])
    storage.save(bybit_crypto, [_instrument("BYBIT.CRYPTO.BTCUSDT")])
    storage.save(tbank_share, [_instrument("MOEX.SHARE.SBER", "Sber")])

    assert storage.keys() == [bybit_crypto, bybit_perp, tbank_share]
    assert storage.keys(InstrumentKey(DataProvider.BYBIT)) == [
        bybit_crypto,
        bybit_perp,
    ]
    assert storage.keys(InstrumentKey(DataProvider.TBANK, Exchange.MOEX)) == [
        tbank_share
    ]


def test_keys_with_file_key_raises(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    file_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )

    with pytest.raises(ValueError, match="Expected directory key"):
        storage.keys(file_key)


def test_size_file_and_directories(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    crypto_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    perp_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )
    tbank_key = InstrumentKey(
        DataProvider.TBANK, Exchange.MOEX, Category.SHARE
    )

    storage.save(crypto_key, [_instrument("BYBIT.CRYPTO.BTCUSDT")])
    storage.save(perp_key, [_instrument("BYBIT.PERPETUAL.ETHUSDT")])
    storage.save(tbank_key, [_instrument("MOEX.SHARE.SBER", "Sber")])

    crypto_size = (tmp_path / crypto_key.path()).stat().st_size
    perp_size = (tmp_path / perp_key.path()).stat().st_size
    tbank_size = (tmp_path / tbank_key.path()).stat().st_size

    assert storage.size(crypto_key) == crypto_size
    assert storage.size(perp_key) == perp_size
    assert (
        storage.size(InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT))
        == crypto_size + perp_size
    )
    assert storage.size(InstrumentKey(DataProvider.BYBIT)) == (
        crypto_size + perp_size
    )
    assert storage.size(InstrumentKey(DataProvider.TBANK)) == tbank_size


@pytest.mark.parametrize(
    "key",
    [
        InstrumentKey(DataProvider.BYBIT),
        InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT),
        InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO),
    ],
)
def test_size_missing_path_raises(tmp_path: Path, key: InstrumentKey) -> None:
    storage = InstrumentStorage(tmp_path)

    with pytest.raises(FileNotFoundError, match="Instruments path not found"):
        storage.size(key)


def test_delete_file_prunes_empty_dirs(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    crypto_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    perp_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )

    storage.save(crypto_key, [_instrument("BYBIT.CRYPTO.BTCUSDT")])
    storage.save(perp_key, [_instrument("BYBIT.PERPETUAL.BTCUSDT")])

    storage.delete(crypto_key)
    assert not storage.is_exist(crypto_key)
    assert storage.is_exist(perp_key)

    storage.delete(perp_key)
    assert not storage.is_exist(perp_key)
    assert not storage.is_exist(InstrumentKey(DataProvider.BYBIT))
    assert tmp_path.exists()
    assert list(tmp_path.iterdir()) == []


def test_delete_provider_dir(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    crypto_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    perp_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
    )

    storage.save(crypto_key, [_instrument("BYBIT.CRYPTO.BTCUSDT")])
    storage.save(perp_key, [_instrument("BYBIT.PERPETUAL.BTCUSDT")])

    storage.delete(InstrumentKey(DataProvider.BYBIT))

    assert list(tmp_path.iterdir()) == []


def test_delete_nonexistent_is_noop(tmp_path: Path) -> None:
    storage = InstrumentStorage(tmp_path)
    key = InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO)

    storage.delete(key)
    assert list(tmp_path.iterdir()) == []
