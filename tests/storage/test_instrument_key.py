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
from avin.storage.instrument_key import InstrumentKey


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


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        (
            Path("bybit/bybit/perpetual.json"),
            InstrumentKey(
                DataProvider.BYBIT, Exchange.BYBIT, Category.PERPETUAL
            ),
        ),
        (
            Path("tbank/moex/share.json"),
            InstrumentKey(DataProvider.TBANK, Exchange.MOEX, Category.SHARE),
        ),
    ],
)
def test_instrument_key_from_path_valid(
    path: Path, expected: InstrumentKey
) -> None:
    assert InstrumentKey.from_path(path) == expected


@pytest.mark.parametrize(
    "invalid_arg", ["bybit/bybit/crypto.json", 123, None]
)
def test_instrument_key_from_path_invalid_type(invalid_arg: object) -> None:
    with pytest.raises(TypeError, match="Expected Path"):
        InstrumentKey.from_path(invalid_arg)  # type: ignore[arg-type]


def test_instrument_key_from_path_absolute_raises() -> None:
    with pytest.raises(ValueError, match="Expected relative path"):
        InstrumentKey.from_path(Path("/bybit/bybit/crypto.json"))


@pytest.mark.parametrize(
    "bad_path",
    [
        Path("bybit"),
        Path("bybit/bybit"),
        Path("bybit/bybit/crypto/extra.json"),
        Path("bybit/bybit/crypto.txt"),
        Path("bybit/bybit/crypto"),
    ],
)
def test_instrument_key_from_path_invalid_structure(bad_path: Path) -> None:
    with pytest.raises(ValueError, match="Invalid instrument key path"):
        InstrumentKey.from_path(bad_path)


@pytest.mark.parametrize(
    "unknown_path",
    [
        Path("unknown/bybit/crypto.json"),
        Path("bybit/unknown/crypto.json"),
        Path("bybit/bybit/unknown.json"),
    ],
)
def test_instrument_key_from_path_unknown_domain_key(
    unknown_path: Path,
) -> None:
    with pytest.raises(ValueError):
        InstrumentKey.from_path(unknown_path)
