# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import override

import msgspec

from avin.domain.time import Time
from avin.indicator.waves.extremum_kind import ExtremumKind
from avin.indicator.waves.rank import Rank


class Extremum(msgspec.Struct, frozen=True):
    t: Time
    rank: Rank
    kind: ExtremumKind
    price: float
    idx: int = 0

    @override
    def __str__(self) -> str:
        return f"Extremum {self.t} {self.rank} {self.kind} {self.price}"

    @property
    def ts(self) -> int:
        return self.t.ts

    @property
    def is_min(self) -> bool:
        return self.kind is ExtremumKind.MIN

    @property
    def is_max(self) -> bool:
        return self.kind is ExtremumKind.MAX

    @property
    def is_r1(self) -> bool:
        return self.rank is Rank.R1

    @property
    def is_r2(self) -> bool:
        return self.rank is Rank.R2

    @property
    def is_r3(self) -> bool:
        return self.rank is Rank.R3

    @property
    def is_r4(self) -> bool:
        return self.rank is Rank.R4

    @property
    def is_r5(self) -> bool:
        return self.rank is Rank.R5

    def with_rank(self, rank: Rank) -> Extremum:
        return Extremum(
            t=self.t,
            rank=rank,
            kind=self.kind,
            price=self.price,
            idx=self.idx,
        )
