# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import msgspec

from avin.domain.asset.asset import AnyAsset
from avin.domain.instrument.watchlist import Watchlist


class WatchlistChanged(msgspec.Struct, frozen=True):
    watchlist: Watchlist


class AssetChanged(msgspec.Struct, frozen=True):
    asset: AnyAsset


type InstrumentEvent = WatchlistChanged | AssetChanged
