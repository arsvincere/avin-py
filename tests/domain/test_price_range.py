# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from avin.domain.price import Price
from avin.domain.price_range import PriceRange  # поправь путь импорта


class TestPriceRange:
    def test_creation_str_and_width(self) -> None:
        low = Price(100.5)
        high = Price(105.75)
        pr = PriceRange(low, high)

        assert pr.low == low
        assert pr.high == high
        assert str(pr) == "[100.5, 105.75]"
        assert pr.width() == pytest.approx(5.25)

    def test_zero_width_range(self) -> None:
        p = Price(250.0)
        pr = PriceRange(p, p)

        assert pr.width() == 0.0
        assert str(pr) == "[250.0, 250.0]"
        assert (p in pr) is True

    def test_contains_closed_boundaries(self) -> None:
        below = Price(99.99)
        low = Price(100.0)
        middle = Price(102.5)
        high = Price(105.0)
        above = Price(105.01)

        pr = PriceRange(low, high)

        assert (below in pr) is False
        assert (low in pr) is True
        assert (middle in pr) is True
        assert (high in pr) is True
        assert (above in pr) is False

    def test_equality_hashing_and_immutability(self) -> None:
        pr1 = PriceRange(Price(10.0), Price(20.0))
        pr2 = PriceRange(Price(10), Price(20))
        pr3 = PriceRange(Price(10.0), Price(25.0))

        assert pr1 == pr2
        assert pr1 != pr3
        assert hash(pr1) == hash(pr2)
        assert len({pr1, pr2, pr3}) == 2

        with pytest.raises(FrozenInstanceError):
            pr1.low = Price(5.0)  # type: ignore[misc]

    def test_low_greater_than_high_raises_value_error(self) -> None:
        low = Price(110.0)
        high = Price(100.0)

        with pytest.raises(ValueError, match="PriceRange low > high"):
            PriceRange(low, high)

    @pytest.mark.parametrize(
        ("low", "high", "expected_msg"),
        [
            (10.0, Price(20.0), "Expected Price, got float"),
            (10, Price(20.0), "Expected Price, got int"),
            (None, Price(20.0), "Expected Price, got NoneType"),
            (Price(10.0), 20.0, "Expected Price, got float"),
            (Price(10.0), "20.0", "Expected Price, got str"),
            (Price(10.0), None, "Expected Price, got NoneType"),
        ],
    )
    def test_init_invalid_types_raise_type_error(
        self, low: object, high: object, expected_msg: str
    ) -> None:
        with pytest.raises(TypeError, match=expected_msg):
            PriceRange(low, high)  # type: ignore[arg-type]

    @pytest.mark.parametrize("invalid_item", [None, 102.5, "102.5"])
    def test_contains_invalid_type_raises_type_error(
        self, invalid_item: object
    ) -> None:
        pr = PriceRange(Price(100.0), Price(105.0))
        expected_type = type(invalid_item).__name__

        with pytest.raises(
            TypeError, match=f"Expected Price, got {expected_type}"
        ):
            _ = invalid_item in pr  # type: ignore[operator]
