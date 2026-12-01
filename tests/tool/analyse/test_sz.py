# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

# from __future__ import annotations
#
# import pytest
# from avin.analytics.sz import Sz
#
#
# class TestSz:
#     def test_from_cdf_and_percent(self) -> None:
#         assert Sz.from_cdf(0.0) is Sz.XS
#         assert Sz.from_cdf(0.099) is Sz.XS
#         assert Sz.from_cdf(0.10) is Sz.S
#         assert Sz.from_cdf(0.299) is Sz.S
#         assert Sz.from_cdf(0.30) is Sz.M
#         assert Sz.from_cdf(0.699) is Sz.M
#         assert Sz.from_cdf(0.70) is Sz.L
#         assert Sz.from_cdf(0.899) is Sz.L
#         assert Sz.from_cdf(0.90) is Sz.XL
#         assert Sz.from_cdf(1.0) is Sz.XL
#
#         assert Sz.from_percent(50.0) is Sz.M
#         assert Sz.from_percent(100.0) is Sz.XL
#
#     def test_invalid_values(self) -> None:
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Sz.from_cdf(-0.01)
#
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Sz.from_cdf(1.01)
#
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Sz.from_percent(-1.0)
#
#         with pytest.raises(ValueError, match="Invalid percent"):
#             Sz.from_percent(100.1)
#
#     def test_properties(self) -> None:
#         assert str(Sz.M) == "M"
#         assert Sz.M.range == (30.0, 70.0)
