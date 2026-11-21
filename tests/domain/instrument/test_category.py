# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.instrument.category import Category


class TestCategory:
    def test_all_members_covered_in_str_test(self) -> None:
        assert len(Category) == 9

    @pytest.mark.parametrize(
        ("member", "expected_str"),
        [
            (Category.INDEX, "Index"),
            (Category.SHARE, "Share"),
            (Category.FUTURE, "Future"),
            (Category.BOND, "Bond"),
            (Category.OPTION, "Option"),
            (Category.ETF, "ETF"),
            (Category.CURRENCY, "Currency"),
            (Category.CRYPTO, "Crypto"),
            (Category.PERPETUAL, "Perpetual"),
        ],
    )
    def test_str_representation(
        self, member: Category, expected_str: str
    ) -> None:
        assert str(member) == expected_str

    @pytest.mark.parametrize("member", list(Category))
    def test_key(self, member: Category) -> None:
        assert member.key() == member.name.lower()

    @pytest.mark.parametrize("member", list(Category))
    def test_roundtrip_key(self, member: Category) -> None:
        assert Category.from_key(member.key()) is member

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("share", Category.SHARE),
            ("SHARE", Category.SHARE),
            ("ShArE", Category.SHARE),
            ("  perpetual\n\t ", Category.PERPETUAL),
            ("etf", Category.ETF),
            ("ETF", Category.ETF),
            (" CrYpTo ", Category.CRYPTO),
        ],
    )
    def test_from_key_valid(self, raw: str, expected: Category) -> None:
        assert Category.from_key(raw) is expected

    @pytest.mark.parametrize(
        "invalid_key", ["", "   ", "spot", "linear", "stock", "unknown"]
    )
    def test_from_key_unknown_raises_value_error(
        self, invalid_key: str
    ) -> None:
        with pytest.raises(
            ValueError, match=f"Unknown category '{invalid_key}'"
        ):
            Category.from_key(invalid_key)

    @pytest.mark.parametrize(
        "non_str",
        [None, 123, 3.14, ["share"], {"key": "share"}, Category.SHARE],
    )
    def test_from_key_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            Category.from_key(non_str)  # type: ignore[arg-type]
