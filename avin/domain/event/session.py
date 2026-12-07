# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.market.venue import Venue


class VenueChanged(msgspec.Struct, frozen=True):
    venue: Venue


type SessionEvent = VenueChanged
