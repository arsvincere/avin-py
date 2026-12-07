# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.indicator.meta import IndicatorMeta


class IndicatorAdded(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


class IndicatorRemoved(msgspec.Struct, frozen=True):
    meta: IndicatorMeta


type IndicatorEvent = IndicatorAdded | IndicatorRemoved
