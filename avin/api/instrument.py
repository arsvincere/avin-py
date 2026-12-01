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
    ) -> InstrumentInfo:
        ctx = Context.default()

        if isinstance(iid, str):
            iid = InstrumentId.parse(iid)
        elif not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected str or InstrumentId, got {type(iid).__name__}"
            )

        if provider is not None and not isinstance(provider, Provider):
            raise TypeError(
                f"Expected Provider, got {type(provider).__name__}"
            )
        if provider is None:
            provider = iid.exchange.provider()
        if provider is None:
            provider = ctx.ws.cfg.data_provider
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
    ) -> list[InstrumentInfo]:
        ctx = Context.default()

        if not isinstance(query, str):
            raise TypeError(f"Expected str, got {type(query).__name__}")
        if provider is not None and not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if exchange is not None and not isinstance(exchange, Exchange):
            raise TypeError(
                f"Expected Exchange, got {type(exchange).__name__}"
            )
        if category is not None and not isinstance(category, Category):
            raise TypeError(
                f"Expected Category, got {type(category).__name__}"
            )

        return ctx.service.instruments.search(
            query=query,
            provider=provider,
            exchange=exchange,
            category=category,
        )
