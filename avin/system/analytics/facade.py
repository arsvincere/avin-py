# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.runtime.context import Context
from avin.system.analytics.bar.profiler import BarProfiler


class Analytics:
    _bar: BarProfiler | None = None

    @classmethod
    def bar(cls) -> BarProfiler:
        if cls._bar is None:
            ctx = Context.default()
            cls._bar = BarProfiler(ctx.service)

        return cls._bar
