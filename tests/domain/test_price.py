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


class TestPrice:
    def test_creation_and_str(self) -> None:
        p = Price(Decimal("123.45"))
        assert p.value == Decimal("123.45")
        assert str(p) == "123.45"

    def test_str_avoids_scientific_notation(self) -> None:
        # Проверка, что мелкие цены (например, шиткоины на Bybit)
        # не превращаются в '1E-8'
        p = Price(Decimal("0.00000001"))
        assert str(p) == "0.00000001"

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("100", Decimal("100")),
            ("100.50", Decimal("100.50")),
            ("  0.000123 \n\t ", Decimal("0.000123")),
            (
                "-15.5",
                Decimal("-15.5"),
            ),  # на фьючерсах/спредах цена бывает отрицательной
            ("1e-5", Decimal("0.00001")),
        ],
    )
    def test_from_str_valid(self, raw: str, expected: Decimal) -> None:
        p = Price.from_str(raw)
        assert p.value == expected

    @pytest.mark.parametrize(
        ("raw", "expected_str"),
        [
            (1.12543, "1.12543"),
            (0.1, "0.1"),
            (100, "100"),
            (0.0, "0.0"),
        ],
    )
    def test_from_float_avoids_binary_float_artifacts(
        self, raw: float | int, expected_str: str
    ) -> None:
        p = Price.from_float(raw)
        assert p.value == Decimal(expected_str)
        assert str(p) == expected_str

    def test_ordering_equality_and_immutability(self) -> None:
        p1 = Price(Decimal("10.5"))
        p2 = Price.from_str("10.50")
        p3 = Price.from_float(20.0)

        assert p1 == p2
        assert p1 < p3
        assert p1 <= p2 <= p3
        assert p3 > p1
        assert len({p1, p2, p3}) == 2

        with pytest.raises(FrozenInstanceError):
            p1.value = Decimal("99.9")  # type: ignore[misc]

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
        with pytest.raises(ValueError, match="Price must be finite"):
            Price(non_finite)

    @pytest.mark.parametrize("non_decimal", [None, 100, 100.5, "100.5", True])
    def test_init_non_decimal_raises_type_error(
        self, non_decimal: object
    ) -> None:
        expected_type = type(non_decimal).__name__
        with pytest.raises(
            TypeError, match=f"Expected Decimal, got {expected_type}"
        ):
            Price(non_decimal)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "invalid_str", ["", "   ", "abc", "100,50", "NaN", "Infinity", "-Inf"]
    )
    def test_from_str_invalid_raises_value_error(
        self, invalid_str: str
    ) -> None:
        with pytest.raises(ValueError):
            Price.from_str(invalid_str)

    @pytest.mark.parametrize("non_str", [None, 100, 100.5, Decimal("100.5")])
    def test_from_str_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            Price.from_str(non_str)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "non_finite_float", [float("nan"), float("inf"), float("-inf")]
    )
    def test_from_float_non_finite_raises_value_error(
        self, non_finite_float: float
    ) -> None:
        with pytest.raises(ValueError, match="Price must be finite"):
            Price.from_float(non_finite_float)

    @pytest.mark.parametrize(
        "invalid_arg", [None, "100.5", Decimal("100.5"), True, False]
    )
    def test_from_float_invalid_type_raises_type_error(
        self, invalid_arg: object
    ) -> None:
        expected_type = type(invalid_arg).__name__
        with pytest.raises(
            TypeError, match=f"Expected float or int, got {expected_type}"
        ):
            Price.from_float(invalid_arg)  # type: ignore[arg-type]
