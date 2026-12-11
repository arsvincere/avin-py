# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Sequence
from typing import Any

from avin.domain.account.position import Position
from avin.domain.chart.bar import Bar
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.data.provider import Provider
from avin.domain.event.protocol import EventSink
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.money import Money
from avin.domain.market.venue import Venue
from avin.domain.order.order import AnyOrder
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.error import BybitHttpError
from avin.gateway.bybit.http import BybitHttp
from avin.gateway.bybit.mapper import Mapper
from avin.gateway.bybit.ws import BybitWs

log = logging.getLogger(__name__)

_KLINE_LIMIT = 1000
_PRIVATE_TOPICS = ("order", "execution", "position")


class BybitGateway:
    def __init__(
        self,
        api_key: str | None,
        api_secret: str | None,
        sink: EventSink,
    ) -> None:
        self._api_key = api_key
        self._api_secret = api_secret
        self._sink = sink
        self._http = BybitHttp(api_key, api_secret)
        self._ws = BybitWs(
            api_key=api_key,
            api_secret=api_secret,
            on_public=self._on_public_msg,
            on_private=self._on_private_msg,
        )
        self._private_subscribed = False

    @property
    def venue(self) -> Venue:
        return Venue.BYBIT

    @property
    def provider(self) -> Provider:
        return Provider.BYBIT

    async def connect(self) -> None:
        await self._http.open()
        if self._api_key and self._api_secret:
            await self._ensure_private_stream()

    async def disconnect(self) -> None:
        self._private_subscribed = False
        await self._ws.close()
        await self._http.close()

    async def fetch_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        time_range: TimeRange,
    ) -> list[Bar]:
        category = Mapper.to_bybit_category(iid.category)
        symbol = str(iid.ticker)
        interval = Mapper.to_bybit_tf(tf)
        start_ms = Mapper.to_bybit_time(time_range.begin)
        end_ms = Mapper.to_bybit_time(time_range.end) - 1

        if start_ms > end_ms:
            return []

        # TODO: а если больше 1000 баров запросили????
        # В BybitGateway.fetch_bars стоит _KLINE_LIMIT = 1000. Для стартовых
        # 500–1000 баров графика этого хватает, но если backfill запросит
        # сразу 3000 минутных свечей с биржи (когда их нет в локальном
        # Parquet), Bybit отдаст только последние 1000 из запрошенного окна.
        # Если backfill в UI делает запросы пачками по <= 1000 баров — всё
        # отлично, просто стоит помнить об этом лимите.
        raw_bars = await self._http.fetch_raw_bars(
            category=category,
            symbol=symbol,
            interval=interval,
            start=start_ms,
            end=end_ms,
            limit=_KLINE_LIMIT,
        )

        return Mapper.from_bybit_raw_bars(raw_bars)

    async def subscribe_bars(
        self,
        subscriptions: Sequence[SubscribeBars],
    ) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.subscribe_public(category, topics)

    async def unsubscribe_bars(
        self,
        subscriptions: Sequence[UnsubscribeBars],
    ) -> None:
        grouped: dict[str, list[str]] = defaultdict(list)
        for sub in subscriptions:
            category = Mapper.to_bybit_category(sub.iid.category)
            topic = Mapper.to_bybit_topic(sub)
            grouped[category].append(topic)

        for category, topics in grouped.items():
            await self._ws.unsubscribe_public(category, topics)

    async def post_order(self, cmd: PostOrder) -> None:
        await self._ensure_private_stream()
        payload = Mapper.to_bybit_post_payload(cmd)

        try:
            await self._http.post_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to post order {cmd.order.id}: {exc}")
            raise

    async def amend_order(self, cmd: AmendOrder) -> None:
        await self._ensure_private_stream()
        payload = Mapper.to_bybit_amend_payload(cmd)

        try:
            await self._http.amend_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to amend order {cmd.order.id}: {exc}")
            raise

    async def cancel_order(self, cmd: CancelOrder) -> None:
        await self._ensure_private_stream()
        payload = Mapper.to_bybit_cancel_payload(cmd)

        try:
            await self._http.cancel_order(payload)
        except BybitHttpError as exc:
            log.error(f"Failed to cancel order {cmd.order.id}: {exc}")
            raise

    async def fetch_balances(self) -> list[Money]:
        raw_accounts = await self._http.fetch_wallet_balance("UNIFIED")

        return Mapper.from_bybit_balances(raw_accounts)

    async def fetch_open_orders(self) -> list[AnyOrder]:
        orders: list[AnyOrder] = []
        for cat in (Category.PERPETUAL, Category.SPOT):
            bybit_cat = Mapper.to_bybit_category(cat)
            settle = "USDT" if cat is Category.PERPETUAL else None
            raw = await self._http.fetch_open_orders(
                category=bybit_cat,
                settle_coin=settle,
            )
            orders.extend(Mapper.from_bybit_open_orders(bybit_cat, raw))

        return orders

    async def fetch_positions(self) -> list[Position]:
        bybit_cat = Mapper.to_bybit_category(Category.PERPETUAL)
        raw = await self._http.fetch_positions(
            category=bybit_cat,
            settle_coin="USDT",
        )

        return Mapper.from_bybit_positions(bybit_cat, raw)

    def _on_public_msg(self, category: str, msg: dict[str, Any]) -> None:
        topic = str(msg.get("topic", ""))
        if not topic.startswith("kline."):
            return

        for event in Mapper.from_bybit_ws_kline(category, msg):
            self._sink.send_event(event)

    def _on_private_msg(self, _tag: str, msg: dict[str, Any]) -> None:
        topic = str(msg.get("topic", ""))
        if topic == "order":
            for event in Mapper.from_bybit_ws_order(msg):
                self._sink.send_event(event)
        elif topic == "execution":
            for event in Mapper.from_bybit_ws_execution(msg):
                self._sink.send_event(event)
        elif topic == "position":
            for event in Mapper.from_bybit_ws_position(msg):
                self._sink.send_event(event)

    async def _ensure_private_stream(self) -> None:
        if self._private_subscribed:
            return

        await self._ws.subscribe_private(_PRIVATE_TOPICS)
        self._private_subscribed = True
