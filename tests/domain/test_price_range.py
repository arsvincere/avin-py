# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest
from avin.domain.price import Price
from avin.domain.price_range import PriceRange


class TestPriceRange:
    def test_creation_str_and_width(self) -> None:
        low = Price.from_str("100.50")
        high = Price.from_str("105.75")
        pr = PriceRange(low, high)

        assert pr.low == low
        assert pr.high == high
        assert str(pr) == "[100.50, 105.75]"
        assert pr.width() == Decimal("5.25")

    def test_zero_width_range(self) -> None:
        p = Price.from_str("250.00")
        pr = PriceRange(p, p)

        assert pr.width() == Decimal("0.00")
        assert str(pr) == "[250.00, 250.00]"
        # Закрытый интервал [p, p] включает граничную точку p
        assert (p in pr) is True

    def test_contains_closed_boundaries(self) -> None:
        below = Price.from_str("99.99")
        low = Price.from_str("100.00")
        middle = Price.from_str("102.50")
        high = Price.from_str("105.00")
        above = Price.from_str("105.01")

        pr = PriceRange(low, high)

        assert (below in pr) is False
        assert (low in pr) is True  # левая граница включена
        assert (middle in pr) is True
        assert (high in pr) is True  # правая граница включена
        assert (above in pr) is False

    def test_equality_hashing_and_immutability(self) -> None:
        pr1 = PriceRange(Price.from_str("10"), Price.from_str("20"))
        pr2 = PriceRange(Price.from_str("10.0"), Price.from_str("20.0"))
        pr3 = PriceRange(Price.from_str("10"), Price.from_str("25"))

        assert pr1 == pr2
        assert pr1 != pr3
        assert hash(pr1) == hash(pr2)
        assert len({pr1, pr2, pr3}) == 2

        with pytest.raises(FrozenInstanceError):
            pr1.low = Price.from_str("5")  # type: ignore[misc]

    def test_low_greater_than_high_raises_value_error(self) -> None:
        low = Price.from_str("110.0")
        high = Price.from_str("100.0")

        with pytest.raises(ValueError, match="PriceRange low > high"):
            PriceRange(low, high)

    @pytest.mark.parametrize(
        ("low", "high", "expected_msg"),
        [
            (
                Decimal("10"),
                Price.from_str("20"),
                "Expected Price, got Decimal",
            ),
            (10.0, Price.from_str("20"), "Expected Price, got float"),
            (None, Price.from_str("20"), "Expected Price, got NoneType"),
            (
                Price.from_str("10"),
                Decimal("20"),
                "Expected Price, got Decimal",
            ),
            (Price.from_str("10"), "20", "Expected Price, got str"),
            (Price.from_str("10"), None, "Expected Price, got NoneType"),
        ],
    )
    def test_init_invalid_types_raise_type_error(
        self, low: object, high: object, expected_msg: str
    ) -> None:
        with pytest.raises(TypeError, match=expected_msg):
            PriceRange(low, high)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "invalid_item", [None, 102.5, Decimal("102.5"), "102.5"]
    )
    def test_contains_invalid_type_raises_type_error(
        self, invalid_item: object
    ) -> None:
        pr = PriceRange(Price.from_str("100"), Price.from_str("105"))
        expected_type = type(invalid_item).__name__

        with pytest.raises(
            TypeError, match=f"Expected Price, got {expected_type}"
        ):
            _ = invalid_item in pr  # type: ignore[operator]
