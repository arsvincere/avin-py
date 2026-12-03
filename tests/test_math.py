# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.math import round_sig


@pytest.mark.parametrize(
    ("value", "sig", "expected"),
    [
        (0.0, 3, 0.0),
        (-0.0, 3, 0.0),
        (1234.56, 3, 1230.0),
        (1235.56, 3, 1240.0),
        (0.0012345, 3, 0.00123),
        (-0.04567, 2, -0.046),
        (9.8765, 4, 9.877),
    ],
)
def test_round_sig(value: float, sig: int, expected: float) -> None:
    assert round_sig(value, sig) == expected
