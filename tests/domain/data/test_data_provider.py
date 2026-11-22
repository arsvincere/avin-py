# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.data_provider import DataProvider


class TestDataProvider:
    @pytest.mark.parametrize(
        ("member", "expected_str", "expected_key"),
        [
            (DataProvider.BYBIT, "Bybit", "bybit"),
            (DataProvider.TBANK, "T-Bank", "tbank"),
            (DataProvider.MOEXALGO, "MOEX ALGOPACK", "moexalgo"),
        ],
    )
    def test_str_and_key(
        self, member: DataProvider, expected_str: str, expected_key: str
    ) -> None:
        assert str(member) == expected_str
        assert member.key() == expected_key

    def test_all_members_covered(self) -> None:
        assert len(DataProvider) == 3

    @pytest.mark.parametrize("member", list(DataProvider))
    def test_roundtrip_key(self, member: DataProvider) -> None:
        assert DataProvider.from_key(member.key()) is member

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("bybit", DataProvider.BYBIT),
            ("BYBIT", DataProvider.BYBIT),
            ("tbank", DataProvider.TBANK),
            ("  TBANK \n\t ", DataProvider.TBANK),
            ("moexalgo", DataProvider.MOEXALGO),
            ("MoExAlGo", DataProvider.MOEXALGO),
        ],
    )
    def test_from_key_valid(self, raw: str, expected: DataProvider) -> None:
        assert DataProvider.from_key(raw) is expected

    @pytest.mark.parametrize(
        "invalid_key", ["", "   ", "t-bank", "moex_", "unknown"]
    )
    def test_from_key_unknown_raises_value_error(
        self, invalid_key: str
    ) -> None:
        with pytest.raises(
            ValueError, match=f"Unknown DataProvider '{invalid_key}'"
        ):
            DataProvider.from_key(invalid_key)

    def test_from_key_error_lists_available_members(self) -> None:
        with pytest.raises(
            ValueError, match="Available: BYBIT, TBANK, MOEXALGO"
        ):
            DataProvider.from_key("invalid")

    @pytest.mark.parametrize(
        "non_str", [None, 123, ["tbank"], DataProvider.TBANK]
    )
    def test_from_key_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            DataProvider.from_key(non_str)  # type: ignore[arg-type]
