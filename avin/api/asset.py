# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.asset.base_asset import BaseAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.runtime.context import Context


class Asset:
    def __new__(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
    ) -> BaseAsset:
        return cls.new(iid, provider=provider)

    @classmethod
    def new(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
    ) -> BaseAsset:
        ctx = Context.default()
        info = _resolve_info(iid, provider, ctx)
        loader = ctx.service.data.loader(info, ctx.ws.cfg.bars_count)

        match info.category:
            case Category.SPOT:
                return Spot(info, loader)
            case Category.PERPETUAL:
                return Perpetual(info, loader)
            case _:
                raise ValueError(
                    f"Unsupported asset category '{info.category}'"
                )

    @classmethod
    def spot(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
    ) -> Spot:
        ctx = Context.default()
        info = _resolve_info(iid, provider, ctx)
        loader = ctx.service.data.loader(info, ctx.ws.cfg.bars_count)
        return Spot(info, loader)

    @classmethod
    def perpetual(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
    ) -> Perpetual:
        ctx = Context.default()
        info = _resolve_info(iid, provider, ctx)
        loader = ctx.service.data.loader(info, ctx.ws.cfg.bars_count)
        return Perpetual(info, loader)


def _resolve_info(
    iid: str | InstrumentId,
    provider: Provider | None,
    ctx: Context,
) -> InstrumentInfo:
    if isinstance(iid, str):
        iid = InstrumentId.parse(iid)
    elif not isinstance(iid, InstrumentId):
        raise TypeError(
            f"Expected str or InstrumentId, got {type(iid).__name__}"
        )

    if provider is not None and not isinstance(provider, Provider):
        raise TypeError(f"Expected Provider, got {type(provider).__name__}")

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
