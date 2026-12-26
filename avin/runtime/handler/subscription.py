# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

import logging

from avin.core.bus import Bus
from avin.core.types import unpack_types
from avin.domain.chart.chart import BarAddResult
from avin.domain.command.venue import (
    SubBars,
    SubBook,
    SubscriptionCommand,
    SubTicks,
    UnsubBars,
    UnsubBook,
    UnsubTicks,
)
from avin.domain.data.provider import Provider
from avin.domain.event.asset import ChartNewBar, ChartUpdBar
from avin.domain.event.dto import BarDto, TickDto
from avin.domain.event.venue import (
    VenueConnected,
    VenueDisconnected,
    VenueReconnected,
)
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.kernel.spawner import Spawner
from avin.runtime.state.facade import State

log = logging.getLogger(__name__)


class SubscriptionHandler:
    def __init__(
        self,
        bus: Bus,
        state: State,
        spawn: Spawner,
    ) -> None:
        self._bus = bus
        self._state = state
        self._spawn = spawn

        self._register_handlers()

    def shutdown(self) -> None:
        for cmd in unpack_types(SubscriptionCommand):
            self._bus.unregister(cmd)

        self._bus.unregister(BarDto)
        self._bus.unregister(TickDto)

        self._bus.unsubscribe(VenueConnected, self._on_venue_connected)
        self._bus.unsubscribe(VenueReconnected, self._on_venue_reconnected)
        self._bus.unsubscribe(VenueDisconnected, self._on_venue_disconnected)

    def _register_handlers(self) -> None:
        self._bus.register(SubBars, self._on_sub_bars)
        self._bus.register(UnsubBars, self._on_unsub_bars)
        self._bus.register(SubTicks, self._on_sub_ticks)
        self._bus.register(UnsubTicks, self._on_unsub_ticks)
        self._bus.register(SubBook, self._on_sub_book)
        self._bus.register(UnsubBook, self._on_unsub_book)
        self._bus.check_group(SubscriptionCommand)

        self._bus.register(BarDto, self._on_bar)
        self._bus.register(TickDto, self._on_tick)

        self._bus.subscribe(VenueConnected, self._on_venue_connected)
        self._bus.subscribe(VenueReconnected, self._on_venue_reconnected)
        self._bus.subscribe(VenueDisconnected, self._on_venue_disconnected)

    # ── Commands ────────────────────────────────────────────────────────────

    def _on_sub_bars(self, cmd: SubBars) -> None:
        log.debug(f"StreamHandler: {cmd}")
        if self._state.stream.is_bars_exist(cmd.iid, cmd.tf):
            return

        self._state.stream.set_bars(cmd.iid, cmd.tf, active=False)
        self._spawn(self._sub_bars(cmd))

    def _on_unsub_bars(self, cmd: UnsubBars) -> None:
        log.debug(f"StreamHandler: {cmd}")
        was_active = self._state.stream.is_bars_active(cmd.iid, cmd.tf)
        self._state.stream.remove_bars(cmd.iid, cmd.tf)
        if was_active:
            self._spawn(self._unsub_bars(cmd))

    def _on_sub_ticks(self, cmd: SubTicks) -> None:
        log.debug(f"StreamHandler: {cmd}")
        if self._state.stream.is_ticks_exist(cmd.iid):
            return

        self._state.stream.set_ticks(cmd.iid, active=False)
        self._spawn(self._sub_ticks(cmd))

    def _on_unsub_ticks(self, cmd: UnsubTicks) -> None:
        log.debug(f"StreamHandler: {cmd}")
        was_active = self._state.stream.is_ticks_active(cmd.iid)
        self._state.stream.remove_ticks(cmd.iid)
        if was_active:
            self._spawn(self._unsub_ticks(cmd))

    def _on_sub_book(self, cmd: SubBook) -> None:
        log.debug(f"StreamHandler: {cmd}")
        if self._state.stream.is_book_exist(cmd.iid):
            return

        self._state.stream.set_book(cmd.iid, cmd.depth, active=False)
        # TODO: sub_book в StreamGate пока не реализован

    def _on_unsub_book(self, cmd: UnsubBook) -> None:
        log.debug(f"StreamHandler: {cmd}")
        self._state.stream.remove_book(cmd.iid)

    # ── Gate DTOs ───────────────────────────────────────────────────────────

    def _on_bar(self, dto: BarDto) -> None:
        iid = InstrumentId(dto.provider, dto.symbol)
        chart = self._state.asset.chart(iid, dto.tf)
        if chart is None:
            return

        result = chart.add(dto.bar)
        match result:
            case BarAddResult.ADDED:
                self._bus.publish(ChartNewBar(chart, dto.bar))
            case BarAddResult.UPDATED:
                self._bus.publish(ChartUpdBar(chart, dto.bar))
            case BarAddResult.IGNORED:
                pass

    def _on_tick(self, dto: TickDto) -> None:
        pass

    # ── Venue Lifecycle ─────────────────────────────────────────────────────

    def _on_venue_connected(self, event: VenueConnected) -> None:
        self._spawn(self._sync_provider(event.venue.provider))

    def _on_venue_reconnected(self, event: VenueReconnected) -> None:
        provider = event.venue.provider
        self._state.stream.reset_active(provider)
        self._spawn(self._sync_provider(provider))

    def _on_venue_disconnected(self, event: VenueDisconnected) -> None:
        self._state.stream.reset_active(event.venue.provider)

    # ── Async Gate Calls ────────────────────────────────────────────────────

    async def _sub_bars(self, cmd: SubBars) -> None:
        gate = self._state.venue.find_stream_gate(cmd.iid.provider)
        if gate is None:
            return

        await gate.sub_bars([cmd])
        if self._state.stream.is_bars_exist(cmd.iid, cmd.tf):
            self._state.stream.set_bars(cmd.iid, cmd.tf, active=True)

    async def _unsub_bars(self, cmd: UnsubBars) -> None:
        gate = self._state.venue.find_stream_gate(cmd.iid.provider)
        if gate is None:
            return

        await gate.unsub_bars([cmd])

    async def _sub_ticks(self, cmd: SubTicks) -> None:
        gate = self._state.venue.find_stream_gate(cmd.iid.provider)
        if gate is None:
            return

        await gate.sub_ticks([cmd])
        if self._state.stream.is_ticks_exist(cmd.iid):
            self._state.stream.set_ticks(cmd.iid, active=True)

    async def _unsub_ticks(self, cmd: UnsubTicks) -> None:
        gate = self._state.venue.find_stream_gate(cmd.iid.provider)
        if gate is None:
            return

        await gate.unsub_ticks([cmd])

    async def _sync_provider(self, provider: Provider) -> None:
        gate = self._state.venue.find_stream_gate(provider)
        if gate is None:
            return

        bars = self._state.stream.pending_bars(provider)
        if bars:
            await gate.sub_bars(bars)
            for sub in bars:
                if self._state.stream.is_bars_exist(sub.iid, sub.tf):
                    self._state.stream.set_bars(sub.iid, sub.tf, active=True)

        ticks = self._state.stream.pending_ticks(provider)
        if ticks:
            await gate.sub_ticks(ticks)
            for sub in ticks:
                if self._state.stream.is_ticks_exist(sub.iid):
                    self._state.stream.set_ticks(sub.iid, active=True)
