# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine, Sequence
from typing import Any

from avin.core.lru_cache import LruCache
from avin.domain.asset.asset import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.chart.chart import Chart
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.event.market import BarEvent, MarketEvent
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import MarketDataGateway
from avin.runtime.context import Context

log = logging.getLogger(__name__)


class MarketDataEngine:
    def __init__(
        self,
        ctx: Context,
        gateway: MarketDataGateway,
        max_assets: int | None = None,
    ) -> None:
        self._ctx = ctx
        self._gateway = gateway
        self._assets = LruCache(
            max_size=max_assets,
            on_evict=self._on_asset_evicted,
        )
        self._subscriptions: set[tuple[InstrumentId, TimeFrame]] = set()
        self._bg_tasks: set[asyncio.Task[Any]] = set()

    @property
    def assets(self) -> tuple[AnyAsset, ...]:
        return self._assets.values()

    def get_asset(self, iid: InstrumentId) -> AnyAsset:
        existing = self._assets.get(iid)
        if existing is not None:
            return existing

        info = self._ctx.service.instruments.get_instrument(
            self._gateway.provider, iid
        )
        asset = _create_asset(info)
        self._assets.put(iid, asset)

        return asset

    async def load_chart(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> Chart:
        asset = self.get_asset(iid)
        now = Time.now()

        try:
            history = self._ctx.service.data.load_bars_last(
                asset.info, tf, bars_count
            )
        except LookupError:
            log.warning(
                f"No historical bars on disk for {iid} ({tf}), "
                "fetching from gateway"
            )
            history = []

        if history:
            tail_begin = tf.end_frame(history[-1].t)
            tail = await self._gateway.fetch_bars(
                iid, tf, TimeRange(tail_begin, now)
            )
            bars = [*history, *tail][-bars_count:]
        else:
            begin = Time(now.ts - tf.nanos * bars_count)
            bars = await self._gateway.fetch_bars(
                iid, tf, TimeRange(begin, now)
            )

        chart = Chart(iid, tf, bars)
        asset.set_chart(chart)

        return chart

    async def subscribe(self, cmds: Sequence[SubscribeBars]) -> None:
        pending = [
            cmd for cmd in cmds if cmd.key() not in self._subscriptions
        ]
        if not pending:
            return

        await self._gateway.subscribe_bars(pending)
        for cmd in pending:
            self._subscriptions.add(cmd.key())

    async def unsubscribe(self, cmds: Sequence[UnsubscribeBars]) -> None:
        active = [cmd for cmd in cmds if cmd.key() in self._subscriptions]
        if not active:
            return

        try:
            await self._gateway.unsubscribe_bars(active)
        except Exception as exc:
            log.error(f"Failed to unsubscribe {active}: {exc}")
        finally:
            for cmd in active:
                self._subscriptions.discard(cmd.key())

    def process(self, event: MarketEvent) -> None:
        match event:
            case BarEvent(iid=iid, tf=tf, bar=bar):
                key = (iid, tf)
                if key not in self._subscriptions:
                    log.error(
                        f"Received bar for unsubscribed {iid} ({tf}), "
                        "forcing unsubscribe"
                    )
                    self._spawn(
                        self._gateway.unsubscribe_bars(
                            (UnsubscribeBars(iid, tf),)
                        )
                    )
                    return

                asset = self._assets.get(iid)
                if asset is None:
                    log.error(
                        f"Subscribed asset {iid} missing from cache, "
                        "dropping subscription"
                    )
                    self._spawn(self.unsubscribe((UnsubscribeBars(iid, tf),)))
                    return

                if not asset.has_chart(tf):
                    log.error(
                        f"Subscribed chart {iid} ({tf}) missing on asset, "
                        "dropping subscription"
                    )
                    self._spawn(self.unsubscribe((UnsubscribeBars(iid, tf),)))
                    return

                asset.chart(tf).add(bar)

    def _on_asset_evicted(self, iid: InstrumentId, asset: AnyAsset) -> None:
        stale_cmds = [
            UnsubscribeBars(iid, tf)
            for tf in asset.charts
            if (iid, tf) in self._subscriptions
        ]
        if stale_cmds:
            self._spawn(self.unsubscribe(stale_cmds))

    def _spawn(self, coro: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(_run_safe(coro))
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)


async def _run_safe(coro: Coroutine[Any, Any, None]) -> None:
    try:
        await coro
    except asyncio.CancelledError:
        raise
    except Exception as exc:
        log.error(f"MarketDataEngine background task failed: {exc}")


def _create_asset(info: InstrumentInfo) -> AnyAsset:
    if info.category is Category.SPOT:
        return Spot(info)

    if info.category is Category.PERPETUAL:
        return Perpetual(info)

    raise ValueError(f"Unsupported asset category: {info.category}")
