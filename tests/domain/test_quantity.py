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
from avin.domain.quantity import Quantity


class TestQuantity:
    def test_creation_and_str(self) -> None:
        q = Quantity(Decimal("10.5"))
        assert q.value == Decimal("10.5")
        assert str(q) == "10.5"

    def test_zero_quantity_is_allowed(self) -> None:
        q = Quantity(Decimal("0"))
        assert q.value == Decimal("0")
        assert str(q) == "0"
        assert Quantity.from_str("0") == q
        assert Quantity.from_float(0) == q

    def test_str_avoids_scientific_notation(self) -> None:
        # Проверка, что мелкие цены (например, шиткоины на Bybit)
        # не превращаются в '1E-8'
        q = Quantity(Decimal("0.00000001"))
        assert str(q) == "0.00000001"

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("0", Decimal("0")),
            ("10", Decimal("10")),
            ("0.005", Decimal("0.005")),
            ("  250.75 \n\t ", Decimal("250.75")),
            ("1e-6", Decimal("0.000001")),
        ],
    )
    def test_from_str_valid(self, raw: str, expected: Decimal) -> None:
        q = Quantity.from_str(raw)
        assert q.value == expected

    @pytest.mark.parametrize(
        ("raw", "expected_str"),
        [
            (0.005, "0.005"),
            (10, "10"),
            (0.1, "0.1"),
            (0.0, "0.0"),
        ],
    )
    def test_from_float_avoids_binary_float_artifacts(
        self, raw: float | int, expected_str: str
    ) -> None:
        q = Quantity.from_float(raw)
        assert q.value == Decimal(expected_str)
        assert str(q) == expected_str

    def test_ordering_equality_and_immutability(self) -> None:
        q1 = Quantity(Decimal("5.0"))
        q2 = Quantity.from_str("5.00")
        q3 = Quantity.from_float(12.5)

        assert q1 == q2
        assert q1 < q3
        assert q1 <= q2 <= q3
        assert q3 > q1
        assert len({q1, q2, q3}) == 2

        with pytest.raises(FrozenInstanceError):
            q1.value = Decimal("100")  # type: ignore[misc]

    @pytest.mark.parametrize(
        "negative_dec",
        [
            Decimal("-0.0001"),
            Decimal("-1"),
            Decimal("-100.5"),
        ],
    )
    def test_negative_decimal_raises_value_error(
        self, negative_dec: Decimal
    ) -> None:
        with pytest.raises(ValueError, match="Quantity cannot be negative"):
            Quantity(negative_dec)

    @pytest.mark.parametrize("negative_input", ["-1", "-0.01", -1, -0.5])
    def test_negative_from_str_and_float_raise_value_error(
        self, negative_input: str | int | float
    ) -> None:
        with pytest.raises(ValueError, match="Quantity cannot be negative"):
            if isinstance(negative_input, str):
                Quantity.from_str(negative_input)
            else:
                Quantity.from_float(negative_input)

    @pytest.mark.parametrize(
        "non_finite",
        [
            Decimal("NaN"),
            Decimal("sNaN"),
            Decimal("Infinity"),
            Decimal("-Infinity"),
        ],
    )
    def test_init_non_finite_decimal_raises_value_error(
        self, non_finite: Decimal
    ) -> None:
        with pytest.raises(ValueError, match="Quantity must be finite"):
            Quantity(non_finite)

    @pytest.mark.parametrize("non_decimal", [None, 10, 10.5, "10.5", True])
    def test_init_non_decimal_raises_type_error(
        self, non_decimal: object
    ) -> None:
        expected_type = type(non_decimal).__name__
        with pytest.raises(
            TypeError, match=f"Expected Decimal, got {expected_type}"
        ):
            Quantity(non_decimal)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "invalid_str", ["", "   ", "abc", "10,5", "NaN", "Infinity"]
    )
    def test_from_str_invalid_raises_value_error(
        self, invalid_str: str
    ) -> None:
        with pytest.raises(ValueError):
            Quantity.from_str(invalid_str)

    @pytest.mark.parametrize("non_str", [None, 10, 10.5, Decimal("10.5")])
    def test_from_str_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            Quantity.from_str(non_str)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "non_finite_float", [float("nan"), float("inf"), float("-inf")]
    )
    def test_from_float_non_finite_raises_value_error(
        self, non_finite_float: float
    ) -> None:
        with pytest.raises(ValueError, match="Quantity must be finite"):
            Quantity.from_float(non_finite_float)

    @pytest.mark.parametrize(
        "invalid_arg", [None, "10.5", Decimal("10.5"), True, False]
    )
    def test_from_float_invalid_type_raises_type_error(
        self, invalid_arg: object
    ) -> None:
        expected_type = type(invalid_arg).__name__
        with pytest.raises(
            TypeError, match=f"Expected float or int, got {expected_type}"
        ):
            Quantity.from_float(invalid_arg)  # type: ignore[arg-type]
