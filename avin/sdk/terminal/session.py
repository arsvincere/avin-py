# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.sdk.context import Context
from avin.workspace.terminal.session import TerminalSessionData


class TerminalSessionManager:
    @staticmethod
    def default() -> TerminalSessionData:
        return TerminalSessionData(
            name="default",
            venue=Venue.BYBIT,
            account=None,
            watchlist=None,
            iid=None,
            tf=TimeFrame.DAY,
            bars_count=1000,
            tick_days=7,
        )

    @staticmethod
    def new(
        name: str,
        *,
        venue: Venue | None = None,
        account: str | None = None,
        watchlist: str | None = None,
        iid: InstrumentId | None = None,
        tf: TimeFrame = TimeFrame.DAY,
        bars_count: int = 1000,
        tick_days: int = 7,
    ) -> TerminalSessionData:
        return TerminalSessionData(
            name=name,
            venue=venue,
            account=account,
            watchlist=watchlist,
            iid=iid,
            tf=tf,
            bars_count=bars_count,
            tick_days=tick_days,
        )

    @staticmethod
    def names(ctx: Context | None = None) -> list[str]:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.terminal.sessions()

    @staticmethod
    def is_exist(name: str, ctx: Context | None = None) -> bool:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.terminal.is_exist(name)

    @staticmethod
    def save(
        session: TerminalSessionData, ctx: Context | None = None
    ) -> None:
        if ctx is None:
            ctx = Context.default()

        ctx.service.terminal.save(session)

    @staticmethod
    def load(name: str, ctx: Context | None = None) -> TerminalSessionData:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.terminal.load(name)

    @staticmethod
    def delete(name: str, ctx: Context | None = None) -> None:
        if ctx is None:
            ctx = Context.default()

        ctx.service.terminal.delete(name)
