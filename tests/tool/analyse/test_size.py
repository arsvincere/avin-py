# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

# from __future__ import annotations
#
# import pytest
# from avin.analytics.size import Size
# from avin.analytics.sz import Sz
#
#
# class TestSize:
#     @pytest.mark.parametrize(
#         ("cdf", "expected"),
#         [
#             (0.000, Size.GREATEST_SMALL),
#             (0.009, Size.GREATEST_SMALL),
#             (0.010, Size.ANOMAL_SMALL),
#             (0.030, Size.EXTRA_SMALL),
#             (0.050, Size.VERY_SMALL),
#             (0.100, Size.SMALLEST),
#             (0.200, Size.SMALLER),
#             (0.300, Size.SMALL),
#             (0.500, Size.MID),
#             (0.600, Size.BIG),
#             (0.700, Size.BIGGER),
#             (0.800, Size.BIGGEST),
#             (0.900, Size.VERY_BIG),
#             (0.950, Size.EXTRA_BIG),
#             (0.970, Size.ANOMAL_BIG),
#             (0.990, Size.GREATEST_BIG),
#             (1.000, Size.GREATEST_BIG),
#         ],
#     )
#     def test_from_cdf(self, cdf: float, expected: Size) -> None:
#         assert Size.from_cdf(cdf) is expected
#
#     def test_from_percent_and_errors(self) -> None:
#         assert Size.from_percent(45.0) is Size.MID
#         assert Size.from_percent(100.0) is Size.GREATEST_BIG
#
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Size.from_cdf(-0.1)
#
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Size.from_percent(101.0)
#
#     def test_properties_and_sz_mapping(self) -> None:
#         assert str(Size.MID) == "Mid"
#         assert Size.MID.range == (40.0, 60.0)
#
#         assert Size.GREATEST_SMALL.sz is Sz.XS
#         assert Size.VERY_SMALL.sz is Sz.XS
#         assert Size.SMALLEST.sz is Sz.S
#         assert Size.SMALLER.sz is Sz.S
#         assert Size.SMALL.sz is Sz.M
#         assert Size.MID.sz is Sz.M
#         assert Size.BIG.sz is Sz.M
#         assert Size.BIGGER.sz is Sz.L
#         assert Size.BIGGEST.sz is Sz.L
#         assert Size.VERY_BIG.sz is Sz.XL
#         assert Size.GREATEST_BIG.sz is Sz.XL
