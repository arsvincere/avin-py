# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class IndicatorKind(enum.StrEnum):
    CHART = "Chart"
    ASSET = "Asset"
    PAIR = "Pair"

    def key(self) -> str:
        return self.name.lower()

    @classmethod
    def from_key(cls, key: str) -> IndicatorKind:
        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown indicator kind '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )
