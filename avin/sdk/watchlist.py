# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist as Watchlist
from avin.domain.market.venue import Venue
from avin.sdk.context import Context


class WatchlistManager(Watchlist):
    @staticmethod
    def default(venue: Venue) -> Watchlist:
        match venue:
            case Venue.BYBIT:
                btc = InstrumentId.parse("bybit.perpetual.btcusdt")
                eth = InstrumentId.parse("bybit.perpetual.ethusdt")
                sol = InstrumentId.parse("bybit.perpetual.solusdt")
                xrp = InstrumentId.parse("bybit.perpetual.xrpusdt")
                return Watchlist("default", [btc, eth, sol, xrp])
            case other:
                raise NotImplementedError(f"Unknown venue: {other}")

    @staticmethod
    def new(
        name: str,
        iids: Iterable[str | InstrumentId] | None = None,
    ) -> Watchlist:
        parsed = [_to_iid(iid) for iid in iids] if iids is not None else []

        return Watchlist(name, parsed)

    @staticmethod
    def names(ctx: Context | None = None) -> list[str]:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.watchlist.names()

    @staticmethod
    def is_exist(name: str, ctx: Context | None = None) -> bool:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.watchlist.is_exist(name)

    @staticmethod
    def save(wl: Watchlist, ctx: Context | None = None) -> None:
        if ctx is None:
            ctx = Context.default()

        ctx.service.watchlist.save(wl)

    @staticmethod
    def load(name: str, ctx: Context | None = None) -> Watchlist:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.watchlist.load(name)

    @staticmethod
    def delete(name: str, ctx: Context | None = None) -> None:
        if ctx is None:
            ctx = Context.default()

        ctx.service.watchlist.delete(name)


def _to_iid(item: str | InstrumentId) -> InstrumentId:
    if isinstance(item, InstrumentId):
        return item

    if isinstance(item, str):
        return InstrumentId.parse(item)

    raise TypeError(
        f"Expected str or InstrumentId, got {type(item).__name__}"
    )
