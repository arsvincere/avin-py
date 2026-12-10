# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.watchlist import Watchlist as _Watchlist
from avin.runtime.context import Context


class Watchlist(_Watchlist):
    def __init__(
        self,
        name: str,
        iids: Iterable[str | InstrumentId] | None = None,
    ) -> None:
        parsed = [_to_iid(iid) for iid in iids] if iids is not None else []
        super().__init__(name, parsed)

    @classmethod
    def names(cls, ctx: Context | None = None) -> list[str]:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.watchlist.names()

    @classmethod
    def is_exist(cls, name: str, ctx: Context | None = None) -> bool:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.watchlist.is_exist(name)

    @classmethod
    def load(cls, name: str, ctx: Context | None = None) -> Watchlist:
        if ctx is None:
            ctx = Context.default()

        wl = ctx.service.watchlist.load(name)

        return cls(name=wl.name, iids=wl.iids)

    @classmethod
    def save(cls, wl: _Watchlist, ctx: Context | None = None) -> None:
        if ctx is None:
            ctx = Context.default()

        ctx.service.watchlist.save(wl)

    @classmethod
    def delete(cls, name: str, ctx: Context | None = None) -> None:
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
