# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.runtime.context import Context
from avin.tool.analyse.bar.profiler import BarProfiler


class Analytics:
    @classmethod
    def bar(cls) -> BarProfiler:
        ctx = Context.default()
        return BarProfiler(ctx.service)
