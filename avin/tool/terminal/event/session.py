# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec
from avin.domain.account.account import Account
from avin.domain.market.venue import Venue


class VenueChanged(msgspec.Struct, frozen=True):
    venue: Venue


class AccountChanged(msgspec.Struct, frozen=True):
    account: Account


type SessionEvent = VenueChanged | AccountChanged
