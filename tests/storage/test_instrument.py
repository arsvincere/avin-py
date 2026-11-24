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
from avin.storage.instrument import InstrumentKey, InstrumentStorage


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


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file", "is_dir"),
    [
        (
            InstrumentKey(DataProvider.BYBIT),
            Path("bybit"),
            False,
            True,
        ),
        (
            InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT),
            Path("bybit/bybit"),
            False,
            True,
        ),
        (
            InstrumentKey(
                DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
            ),
            Path("bybit/bybit/perpetual.json"),
            True,
            False,
        ),
    ],
)
def test_instrument_key_path_and_flags(
    key: InstrumentKey, expected_path: Path, is_file: bool, is_dir: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is is_dir


def test_instrument_key_category_without_exchange() -> None:
    with pytest.raises(ValueError, match="without 'exchange'"):
        InstrumentKey(DataProvider.BYBIT, category=Category.CRYPTO)


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        ({"provider": "bybit"}, "Expected DataProvider"),
        (
            {"provider": DataProvider.BYBIT, "exchange": "bybit"},
            "Expected Exchange",
        ),
        (
            {
                "provider": DataProvider.BYBIT,
                "exchange": Exchange.BYBIT,
                "category": "crypto",
            },
            "Expected Category",
        ),
    ],
)
def test_instrument_key_invalid_types(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(TypeError, match=error_msg):
        InstrumentKey(**kwargs)  # type: ignore[arg-type]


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
