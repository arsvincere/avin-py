# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.api.instrument import Instrument
from avin.domain.asset.asset import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.context import Context


class Asset:
    def __new__(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> AnyAsset:
        if ctx is None:
            ctx = Context.default()
        info = Instrument.get(iid, provider)
        loader = ctx.service.data.loader(info, ctx.wsp.cfg.default.bars_count)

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
        ctx: Context | None = None,
    ) -> Spot:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)
        loader = ctx.service.data.loader(info, ctx.wsp.cfg.default.bars_count)

        return Spot(info, loader)

    @classmethod
    def perpetual(
        cls,
        iid: str | InstrumentId,
        provider: Provider | None = None,
        ctx: Context | None = None,
    ) -> Perpetual:
        if ctx is None:
            ctx = Context.default()

        info = Instrument.get(iid, provider)
        loader = ctx.service.data.loader(info, ctx.wsp.cfg.default.bars_count)

        return Perpetual(info, loader)
