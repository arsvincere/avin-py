# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.sdk.context import Context
from avin.system.analytics.bar.profiler import BarProfiler
from avin.system.analytics.facade import Analytics


def test_analytics_bar_returns_cached_profiler(
    tmp_ctx: Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(Analytics, "_bar", None)

    first = Analytics.bar()
    second = Analytics.bar()

    assert isinstance(first, BarProfiler)
    assert first is second
    assert first._service is tmp_ctx.service
