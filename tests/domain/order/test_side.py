# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.market.side import Side


def test_int_values_and_math() -> None:
    assert Side.BUY == 1
    assert Side.SELL == -1
    assert Side.BUY.value == 1
    assert Side.SELL.value == -1
    assert 10 * Side.BUY == 10
    assert 10 * Side.SELL == -10


def test_str_and_key() -> None:
    assert str(Side.BUY) == "Buy"
    assert str(Side.SELL) == "Sell"
    assert Side.BUY.key() == "buy"
    assert Side.SELL.key() == "sell"


def test_opposite() -> None:
    assert Side.BUY.opposite() is Side.SELL
    assert Side.SELL.opposite() is Side.BUY
    assert Side.BUY.opposite().opposite() is Side.BUY


@pytest.mark.parametrize("member", list(Side))
def test_roundtrip_key(member: Side) -> None:
    assert Side.from_key(member.key()) is member


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("buy", Side.BUY),
        ("BUY", Side.BUY),
        ("Buy", Side.BUY),
        ("  sell\n\t ", Side.SELL),
        ("SELL", Side.SELL),
        ("Sell", Side.SELL),
    ],
)
def test_from_key_valid(raw: str, expected: Side) -> None:
    assert Side.from_key(raw) is expected


@pytest.mark.parametrize(
    "invalid_key", ["", "   ", "long", "short", "unknown"]
)
def test_from_key_unknown_raises_value_error(invalid_key: str) -> None:
    with pytest.raises(ValueError, match=f"Unknown side '{invalid_key}'"):
        Side.from_key(invalid_key)


def test_from_key_error_lists_available_members() -> None:
    with pytest.raises(ValueError, match="Available: BUY, SELL"):
        Side.from_key("invalid")
