# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.order.side import Side


class TestSide:
    def test_str_and_key(self) -> None:
        assert str(Side.BUY) == "Buy"
        assert str(Side.SELL) == "Sell"
        assert Side.BUY.key() == "buy"
        assert Side.SELL.key() == "sell"

    def test_opposite(self) -> None:
        assert Side.BUY.opposite() is Side.SELL
        assert Side.SELL.opposite() is Side.BUY
        assert Side.BUY.opposite().opposite() is Side.BUY

    @pytest.mark.parametrize("member", list(Side))
    def test_roundtrip_key(self, member: Side) -> None:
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
    def test_from_key_valid(self, raw: str, expected: Side) -> None:
        assert Side.from_key(raw) is expected

    @pytest.mark.parametrize(
        "invalid_key", ["", "   ", "long", "short", "unknown"]
    )
    def test_from_key_unknown_raises_value_error(
        self, invalid_key: str
    ) -> None:
        with pytest.raises(ValueError, match=f"Unknown side '{invalid_key}'"):
            Side.from_key(invalid_key)

    def test_from_key_error_lists_available_members(self) -> None:
        with pytest.raises(ValueError, match="Available: BUY, SELL"):
            Side.from_key("invalid")

    @pytest.mark.parametrize("non_str", [None, 1, -1, True, Side.BUY])
    def test_from_key_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            Side.from_key(non_str)  # type: ignore[arg-type]
