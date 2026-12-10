# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.runtime.context import Context


class Instrument:
    @classmethod
    def get(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> InstrumentInfo:
        if ctx is None:
            ctx = Context.default()

        if isinstance(iid, str):
            iid = InstrumentId.parse(iid)

        if provider is None:
            provider = iid.exchange.provider()
        if provider is None:
            provider = ctx.wsp.cfg.data.provider
        if provider is None:
            raise ValueError(
                f"Cannot resolve data provider for '{iid}'. "
                "Specify 'provider' explicitly or set default in config"
            )

        return ctx.service.instruments.get_instrument(provider, iid)

    @classmethod
    def search(
        cls,
        query: str = "",
        provider: Provider | None = None,
        exchange: Exchange | None = None,
        category: Category | None = None,
        ctx: Context | None = None,
    ) -> list[InstrumentInfo]:
        if ctx is None:
            ctx = Context.default()

        return ctx.service.instruments.search(
            query=query,
            provider=provider,
            exchange=exchange,
            category=category,
        )
