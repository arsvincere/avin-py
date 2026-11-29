# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.provider import Provider
from avin.domain.instrument.exchange import Exchange


def test_all_members_covered_in_str_test() -> None:
    assert len(Exchange) == 2


def test_str_representation() -> None:
    assert str(Exchange.BYBIT) == "Bybit"
    assert str(Exchange.MOEX) == "MOEX"


def test_key() -> None:
    assert Exchange.BYBIT.key() == "bybit"
    assert Exchange.MOEX.key() == "moex"


def test_provider() -> None:
    assert Exchange.BYBIT.provider() is Provider.BYBIT
    assert Exchange.MOEX.provider() is None


@pytest.mark.parametrize("member", list(Exchange))
def test_roundtrip_key(member: Exchange) -> None:
    assert Exchange.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("bybit", Exchange.BYBIT),
        ("BYBIT", Exchange.BYBIT),
        ("  byBIT\n\t ", Exchange.BYBIT),
        ("moex", Exchange.MOEX),
        ("MOEX", Exchange.MOEX),
        (" MoEx ", Exchange.MOEX),
    ],
)
def test_from_key_valid(raw: str, expected: Exchange) -> None:
    assert Exchange.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_value", ["", "   ", "binance", "unknown", "by bit"]
)
def test_from_key_unknown_value_raises(invalid_value: str) -> None:
    with pytest.raises(
        ValueError, match=f"Unknown exchange '{invalid_value}'"
    ):
        Exchange.from_key(invalid_value)


@pytest.mark.parametrize(
    "non_str",
    [None, 123, 3.14, ["bybit"], {"key": "bybit"}, Exchange.BYBIT],
)
def test_from_key_non_str_raises_type_error(non_str: object) -> None:
    expected_type = type(non_str).__name__
    with pytest.raises(TypeError, match=f"Expected str, got {expected_type}"):
        Exchange.from_key(non_str)  # type: ignore[arg-type]
