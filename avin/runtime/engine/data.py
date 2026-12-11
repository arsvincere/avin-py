# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Coroutine, Sequence
from typing import Any

from avin.api.asset import Asset
from avin.api.data import Data
from avin.core.bus import Bus
from avin.domain.asset.asset import AnyAsset
from avin.domain.chart.chart import BarAddResult, Chart
from avin.domain.command.chart import BackFillBars
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.event.chart import (
    ChartBackFilled,
    ChartNewBar,
    ChartUpdBar,
)
from avin.domain.event.market import BarEvent
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import MarketDataGateway
from avin.runtime.context import Context
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)

type Spawner = Callable[[Coroutine[Any, Any, None]], None]

# TODO: не ронять бары, сначала подписка, потом запрос хвоста, потом склейка
# так как график умный - можно загрузить историю, потом подписать, а потом
# подтянуть хвост - и через chart.add добавить


class DataEngine:
    def __init__(
        self,
        ctx: Context,
        bus: Bus,
        state: State,
        spawn: Spawner,
        gateway: MarketDataGateway | None,
    ) -> None:
        self._ctx = ctx
        self._bus = bus
        self._state = state
        self._spawn = spawn
        self._gw = gateway
        self._subscriptions: set[tuple[InstrumentId, TimeFrame]] = set()
        self._inflight: dict[
            tuple[InstrumentId, TimeFrame], asyncio.Future[Chart]
        ] = {}

        self._register_handlers()

    def set_gateway(self, gateway: MarketDataGateway | None) -> None:
        self._gw = gateway

    def reset(self) -> None:
        self._subscriptions.clear()

        for future in self._inflight.values():
            if not future.done():
                future.cancel()

        self._inflight.clear()

    def get_asset(self, iid: InstrumentId) -> AnyAsset:
        existing = self._state.asset.get(iid)
        if existing is not None:
            return existing

        # TODO: продумать поведение при self._gw is None
        provider = self._gw.provider if self._gw is not None else None
        asset = Asset(iid, provider, self._ctx)
        self._state.asset.put(asset)

        return asset

    async def load_chart(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> Chart:
        existing = self._state.asset.chart(iid, tf)
        if existing is not None and len(existing) >= bars_count:
            return existing

        key = (iid, tf)
        inflight = self._inflight.get(key)
        if inflight is not None:
            return await asyncio.shield(inflight)

        loop = asyncio.get_running_loop()
        future: asyncio.Future[Chart] = loop.create_future()
        self._inflight[key] = future

        try:
            chart = await self._fetch_chart(iid, tf, bars_count)
            if not future.done():
                future.set_result(chart)
            return chart
        except Exception as exc:
            if not future.done():
                future.set_exception(exc)
            raise
        finally:
            self._inflight.pop(key, None)

    async def subscribe(self, cmds: Sequence[SubscribeBars]) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        pending = [
            cmd for cmd in cmds if cmd.key() not in self._subscriptions
        ]
        if not pending:
            return

        await self._gw.subscribe_bars(pending)
        for cmd in pending:
            self._subscriptions.add(cmd.key())

    async def unsubscribe(self, cmds: Sequence[UnsubscribeBars]) -> None:
        active = [cmd for cmd in cmds if cmd.key() in self._subscriptions]
        if not active:
            return

        try:
            if self._gw is not None:
                # TODO: продумать поведение при self._gw is None
                await self._gw.unsubscribe_bars(active)
        finally:
            for cmd in active:
                self._subscriptions.discard(cmd.key())

    async def backfill(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        chart = self._state.asset.chart(iid, tf)
        if chart is None:
            return

        end = chart.first.t if chart.first is not None else Time.now()
        begin = Time(end.ts - tf.nanos * bars_count)
        time_range = TimeRange(begin, end)

        try:
            bars = await asyncio.to_thread(
                Data.load_bars,
                iid,
                tf,
                time_range,
                self._gw.provider,
                self._ctx,
            )
        except LookupError:
            bars = await self._gw.fetch_bars(iid, tf, time_range)

        if not bars:
            return

        chart.backfill(bars)
        self._bus.publish(ChartBackFilled(chart, bars))

    def on_asset_evicted(self, iid: InstrumentId, asset: AnyAsset) -> None:
        stale_cmds = [
            UnsubscribeBars(iid, tf)
            for tf in asset.charts
            if (iid, tf) in self._subscriptions
        ]
        if stale_cmds:
            self._spawn(self.unsubscribe(stale_cmds))

    def _register_handlers(self) -> None:
        self._bus.register(SubscribeBars, self._on_subscribe_bars)
        self._bus.register(UnsubscribeBars, self._on_unsubscribe_bars)
        self._bus.register(BackFillBars, self._on_backfill_bars)
        self._bus.register(BarEvent, self._on_bar_event)

    def _on_subscribe_bars(self, cmd: SubscribeBars) -> None:
        self._spawn(self.subscribe((cmd,)))

    def _on_unsubscribe_bars(self, cmd: UnsubscribeBars) -> None:
        self._spawn(self.unsubscribe((cmd,)))

    def _on_backfill_bars(self, cmd: BackFillBars) -> None:
        self._spawn(self.backfill(cmd.iid, cmd.tf, cmd.bars_count))

    def _on_bar_event(self, event: BarEvent) -> None:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            return

        iid = event.iid
        tf = event.tf
        key = (iid, tf)

        if key not in self._subscriptions:
            log.warning(
                f"Received bar for unsubscribed {iid} ({tf}), unsubscribing"
            )
            self._spawn(
                self._gw.unsubscribe_bars((UnsubscribeBars(iid, tf),))
            )
            return

        chart = self._state.asset.chart(iid, tf)
        if chart is None:
            log.warning(
                f"Subscribed chart {iid} ({tf}) missing in state, "
                "dropping subscription"
            )
            self._spawn(self.unsubscribe((UnsubscribeBars(iid, tf),)))
            return

        match chart.add(event.bar):
            case BarAddResult.NEW:
                self._bus.publish(ChartNewBar(chart, event.bar))
            case BarAddResult.UPDATED:
                self._bus.publish(ChartUpdBar(chart, event.bar))
            case BarAddResult.IGNORED:
                pass

    async def _fetch_chart(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        bars_count: int,
    ) -> Chart:
        if self._gw is None:
            # TODO: продумать поведение при self._gw is None
            raise RuntimeError("Gateway is not connected")

        asset = self.get_asset(iid)
        now = Time.now()
        provider = self._gw.provider

        try:
            history = await asyncio.to_thread(
                Data.load_bars_last,
                iid,
                tf,
                bars_count,
                provider,
                self._ctx,
            )
        except LookupError:
            log.info(
                f"No historical bars on disk for {iid} ({tf}), "
                "fetching from gateway"
            )
            history = []

        if history:
            tail_begin = tf.end_frame(history[-1].t)
            tail = await self._gw.fetch_bars(
                iid, tf, TimeRange(tail_begin, now)
            )
            closed_tail = tail[:-1]  # скип текущего незакрытого бара
            if closed_tail:
                self._spawn(
                    asyncio.to_thread(
                        Data.append_bars,
                        iid,
                        tf,
                        closed_tail,
                        provider,
                        self._ctx,
                    )
                )
            bars = [*history, *tail][-bars_count:]
        else:
            begin = Time(now.ts - tf.nanos * bars_count)
            bars = await self._gw.fetch_bars(iid, tf, TimeRange(begin, now))

        chart = Chart(iid, tf, bars)
        asset.set_chart(chart)

        return chart
