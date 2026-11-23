# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from avin.domain.quantity import Quantity


class TestQuantity:
    def test_creation_and_str(self) -> None:
        q = Quantity(10.5)
        assert q.value == 10.5
        assert isinstance(q.value, float)
        assert str(q) == "10.5"

    def test_int_and_zero_converted_to_float(self) -> None:
        q_int = Quantity(10)
        assert q_int.value == 10.0
        assert isinstance(q_int.value, float)
        assert str(q_int) == "10.0"

        q_zero = Quantity(0)
        assert q_zero.value == 0.0
        assert str(q_zero) == "0.0"

    @pytest.mark.parametrize(
        ("raw", "expected_str"),
        [
            (0.000001, "0.000001"),
            (1e-8, "0.00000001"),
            (0.1, "0.1"),
            (0.005, "0.005"),
            (0.0, "0.0"),
        ],
    )
    def test_str_avoids_scientific_notation(
        self, raw: float, expected_str: str
    ) -> None:
        q = Quantity(raw)
        assert str(q) == expected_str

    def test_ordering_equality_and_immutability(self) -> None:
        q1 = Quantity(5.0)
        q2 = Quantity(5)
        q3 = Quantity(12.5)

        assert q1 == q2
        assert q1 < q3
        assert q1 <= q2 <= q3
        assert q3 > q1
        assert len({q1, q2, q3}) == 2

        with pytest.raises(FrozenInstanceError):
            q1.value = 100.0  # type: ignore[misc]

    @pytest.mark.parametrize("negative_val", [-0.0001, -1, -100.5])
    def test_negative_value_raises_value_error(
        self, negative_val: float | int
    ) -> None:
        with pytest.raises(ValueError, match="Quantity cannot be negative"):
            Quantity(negative_val)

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
        with pytest.raises(ValueError, match="Quantity must be finite"):
            Quantity(non_finite)

    @pytest.mark.parametrize(
        "invalid_arg", [None, "10.5", True, False, [10.5]]
    )
    def test_init_invalid_type_raises_type_error(
        self, invalid_arg: object
    ) -> None:
        expected_type = type(invalid_arg).__name__
        with pytest.raises(
            TypeError, match=f"Expected float or int, got {expected_type}"
        ):
            Quantity(invalid_arg)  # type: ignore[arg-type]
