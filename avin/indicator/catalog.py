# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.indicator.factory import (
    AssetIndicatorFactory,
    ChartIndicatorFactory,
)
from avin.domain.indicator.kind import IndicatorKind
from avin.indicator.waves.waves import WavesFactory

type IndicatorFactory = ChartIndicatorFactory | AssetIndicatorFactory


class IndicatorCatalog:
    @staticmethod
    def all() -> tuple[IndicatorMeta, ...]:
        return _ITEMS

    @staticmethod
    def by_kind(kind: IndicatorKind) -> tuple[IndicatorMeta, ...]:
        return tuple(item for item in _ITEMS if item.kind is kind)

    @staticmethod
    def get(name: str) -> IndicatorMeta:
        for item in _ITEMS:
            if item.name == name:
                return item

        raise ValueError(f"Unknown indicator '{name}'")


class IndicatorMeta(msgspec.Struct, frozen=True):
    name: str
    kind: IndicatorKind
    factory: IndicatorFactory


_ITEMS: tuple[IndicatorMeta, ...] = (
    IndicatorMeta(
        name="Waves", kind=IndicatorKind.CHART, factory=WavesFactory()
    ),
)
