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


class TestPrice:
    def test_creation_and_str(self) -> None:
        p = Price(123.45)
        assert p.value == 123.45
        assert isinstance(p.value, float)
        assert str(p) == "123.45"

    def test_int_converted_to_float(self) -> None:
        p = Price(100)
        assert p.value == 100.0
        assert isinstance(p.value, float)
        assert str(p) == "100.0"

    @pytest.mark.parametrize(
        ("raw", "expected_str"),
        [
            (0.00000001, "0.00000001"),
            (1e-10, "0.0000000001"),
            (0.1, "0.1"),
            (1.12543, "1.12543"),
            (-15.5, "-15.5"),
            (0.0, "0.0"),
        ],
    )
    def test_str_avoids_scientific_notation(
        self, raw: float, expected_str: str
    ) -> None:
        p = Price(raw)
        assert str(p) == expected_str

    def test_ordering_equality_and_immutability(self) -> None:
        p1 = Price(10.5)
        p2 = Price(10.50)
        p3 = Price(20.0)

        assert p1 == p2
        assert p1 < p3
        assert p1 <= p2 <= p3
        assert p3 > p1
        assert len({p1, p2, p3}) == 2

        with pytest.raises(FrozenInstanceError):
            p1.value = 99.9  # type: ignore[misc]

    @pytest.mark.parametrize(
        "non_finite",
        [
            float("nan"),
            float("inf"),
            float("-inf"),
        ],
    )
    def test_init_non_finite_raises_value_error(
        self, non_finite: float
    ) -> None:
        with pytest.raises(ValueError, match="Price must be finite"):
            Price(non_finite)

    @pytest.mark.parametrize(
        "invalid_arg", [None, "100.5", True, False, [100.5]]
    )
    def test_init_invalid_type_raises_type_error(
        self, invalid_arg: object
    ) -> None:
        expected_type = type(invalid_arg).__name__
        with pytest.raises(
            TypeError, match=f"Expected float or int, got {expected_type}"
        ):
            Price(invalid_arg)  # type: ignore[arg-type]
