# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Protocol

from avin.domain.id import Id


class ChartIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...


class AssetIndicator(Protocol):
    @property
    def id(self) -> Id: ...

    @property
    def name(self) -> str: ...

    def __eq__(self, other: object) -> bool: ...

    def __hash__(self) -> int: ...
