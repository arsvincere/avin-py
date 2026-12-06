# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.market.venue import Venue


class SelectVenue(msgspec.Struct, frozen=True):
    venue: Venue


class SelectAccount(msgspec.Struct, frozen=True):
    name: str

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Account name cannot be empty")


type SessionCommand = SelectVenue | SelectAccount
