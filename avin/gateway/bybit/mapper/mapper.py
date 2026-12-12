# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from typing import Any

import msgspec

from avin.data.bybit.mapper import (
    from_bybit_bar,
    from_bybit_time,
    to_bybit_category,
    to_bybit_tf,
    to_bybit_time,
)
from avin.domain.account.position import Position
from avin.domain.chart.bar import Bar
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.command.order import AmendOrder, CancelOrder, PostOrder
from avin.domain.event.market import BarEvent
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderEvent,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.event.position import (
    PositionClosed,
    PositionEvent,
    PositionUpdated,
)
from avin.domain.id import Id
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.amount import Amount
from avin.domain.market.currency import Currency
from avin.domain.market.direction import Direction
from avin.domain.market.money import Money
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.bybit.mapper.schema import (
    AccountBalanceItem,
    ExecutionItem,
    OrderItem,
    PositionItem,
    WsExecutionMsg,
    WsKlineItem,
    WsKlineMsg,
    WsOrderMsg,
    WsPositionMsg,
)


class Mapper:
    @staticmethod
    def to_bybit_category(category: Category) -> str:
        return to_bybit_category(category)

    @staticmethod
    def to_bybit_tf(tf: TimeFrame) -> str:
        return to_bybit_tf(tf)

    @staticmethod
    def to_bybit_time(ts_or_time: Any) -> int:
        return to_bybit_time(ts_or_time)

    @staticmethod
    def to_bybit_topic(cmd: SubscribeBars | UnsubscribeBars) -> str:
        interval = to_bybit_tf(cmd.tf)
        ticker = str(cmd.iid.ticker)

        return f"kline.{interval}.{ticker}"

    @staticmethod
    def to_bybit_post_payload(cmd: PostOrder) -> dict[str, Any]:
        order = cmd.order
        payload: dict[str, Any] = {
            "category": to_bybit_category(order.iid.category),
            "symbol": str(order.iid.ticker),
            "side": _to_bybit_side(order.side),
            "qty": str(order.qty),
            "orderLinkId": str(order.id),
        }

        if order.reduce_only:
            payload["reduceOnly"] = True

        match order:
            case MarketOrder():
                payload["orderType"] = "Market"
            case LimitOrder(price=price, tif=tif):
                payload["orderType"] = "Limit"
                payload["price"] = str(price)
                payload["timeInForce"] = _to_bybit_tif(tif)
            case StopOrder(side=side, stop_price=stop_price):
                payload["orderType"] = "Market"
                payload["triggerPrice"] = str(stop_price)
                payload["triggerDirection"] = _trigger_direction(side)
            case StopLimitOrder(
                side=side,
                stop_price=stop_price,
                exec_price=exec_price,
                tif=tif,
            ):
                payload["orderType"] = "Limit"
                payload["price"] = str(exec_price)
                payload["triggerPrice"] = str(stop_price)
                payload["triggerDirection"] = _trigger_direction(side)
                payload["timeInForce"] = _to_bybit_tif(tif)

        return payload

    @staticmethod
    def to_bybit_amend_payload(cmd: AmendOrder) -> dict[str, Any]:
        order = cmd.order
        payload: dict[str, Any] = {
            "category": to_bybit_category(order.iid.category),
            "symbol": str(order.iid.ticker),
            "orderLinkId": str(order.id),
        }

        if cmd.qty is not None:
            payload["qty"] = str(cmd.qty)

        if cmd.stop_price is not None:
            payload["triggerPrice"] = str(cmd.stop_price)

        if cmd.price is not None:
            payload["price"] = str(cmd.price)
        elif cmd.exec_price is not None:
            payload["price"] = str(cmd.exec_price)

        return payload

    @staticmethod
    def to_bybit_cancel_payload(cmd: CancelOrder) -> dict[str, Any]:
        order = cmd.order

        return {
            "category": to_bybit_category(order.iid.category),
            "symbol": str(order.iid.ticker),
            "orderLinkId": str(order.id),
        }

    @staticmethod
    def from_bybit_raw_bars(raw_bars: list[list[str]]) -> list[Bar]:
        bars = [from_bybit_bar(item) for item in raw_bars]
        bars.reverse()

        return bars

    @staticmethod
    def from_bybit_ws_kline(
        category: str,
        raw_msg: dict[str, Any],
    ) -> list[BarEvent]:
        msg = msgspec.convert(raw_msg, type=WsKlineMsg)
        parts = msg.topic.split(".")
        if len(parts) != 3:
            return []

        tf = _from_bybit_tf(parts[1])
        cat = _from_bybit_category(category)
        iid = InstrumentId(Exchange.BYBIT, cat, Ticker(parts[2]))

        return [_to_bar_event(iid, tf, item) for item in msg.data]

    @staticmethod
    def from_bybit_ws_order(raw_msg: dict[str, Any]) -> list[OrderEvent]:
        msg = msgspec.convert(raw_msg, type=WsOrderMsg)
        events: list[OrderEvent] = []

        for item in msg.data:
            event = _to_order_event(item)
            if event is not None:
                events.append(event)

        return events

    @staticmethod
    def from_bybit_ws_execution(raw_msg: dict[str, Any]) -> list[OrderFilled]:
        msg = msgspec.convert(raw_msg, type=WsExecutionMsg)
        events: list[OrderFilled] = []

        for item in msg.data:
            event = _to_order_filled(item)
            if event is not None:
                events.append(event)

        return events

    @staticmethod
    def from_bybit_balances(
        raw_accounts: list[dict[str, Any]],
    ) -> list[Money]:
        accounts = msgspec.convert(
            raw_accounts, type=list[AccountBalanceItem]
        )
        balances: list[Money] = []

        for acc in accounts:
            for coin_item in acc.coin:
                currency = _CURRENCIES.get(coin_item.coin)
                if currency is None:
                    continue

                amount = Amount(float(coin_item.walletBalance))
                balances.append(Money(amount, currency))

        return balances

    @staticmethod
    def from_bybit_open_orders(
        category: str,
        raw_orders: list[dict[str, Any]],
    ) -> list[AnyOrder]:
        items = msgspec.convert(raw_orders, type=list[OrderItem])
        cat = _from_bybit_category(category)
        orders: list[AnyOrder] = []

        for item in items:
            order = _to_domain_order(cat, item)
            if order is not None:
                orders.append(order)

        return orders

    @staticmethod
    def from_bybit_positions(
        category: str,
        raw_positions: list[dict[str, Any]],
    ) -> list[Position]:
        items = msgspec.convert(raw_positions, type=list[PositionItem])
        cat = _from_bybit_category(category)
        positions: list[Position] = []

        for item in items:
            pos = _to_domain_position(cat, item)
            if pos is not None:
                positions.append(pos)

        return positions

    @staticmethod
    def from_bybit_ws_position(
        raw_msg: dict[str, Any],
    ) -> list[PositionEvent]:
        msg = msgspec.convert(raw_msg, type=WsPositionMsg)
        events: list[PositionEvent] = []

        for item in msg.data:
            event = _to_position_event(item)
            if event is not None:
                events.append(event)

        return events


def _to_bybit_side(side: Side) -> str:
    return "Buy" if side is Side.BUY else "Sell"


def _from_bybit_side(side: str) -> Side:
    if side == "Buy":
        return Side.BUY

    if side == "Sell":
        return Side.SELL

    raise ValueError(f"Unknown Bybit side: {side}")


def _to_bybit_tif(tif: TimeInForce) -> str:
    val = _BYBIT_TIF.get(tif)
    if val is None:
        raise ValueError(f"Unsupported Bybit TimeInForce: {tif}")

    return val


def _from_bybit_tif(tif: str) -> TimeInForce:
    val = _FROM_BYBIT_TIF.get(tif)
    if val is None:
        raise ValueError(f"Unknown Bybit TimeInForce: {tif}")

    return val


def _from_bybit_tf(interval: str) -> TimeFrame:
    tf = _FROM_BYBIT_TF.get(interval)
    if tf is None:
        raise ValueError(f"Unknown Bybit interval: {interval}")

    return tf


def _from_bybit_category(category: str) -> Category:
    cat = _FROM_BYBIT_CATEGORY.get(category)
    if cat is None:
        raise ValueError(f"Unknown Bybit category: {category}")

    return cat


def _trigger_direction(side: Side) -> int:
    # 1: срабатывает при росте цены до triggerPrice (стоп-покупка)
    # 2: срабатывает при падении цены до triggerPrice (стоп-продажа)
    return 1 if side is Side.BUY else 2


def _to_bar_event(
    iid: InstrumentId,
    tf: TimeFrame,
    item: WsKlineItem,
) -> BarEvent:
    bar = Bar(
        t=from_bybit_time(item.start),
        o=float(item.open),
        h=float(item.high),
        l=float(item.low),
        c=float(item.close),
        v=float(item.volume),
    )

    return BarEvent(iid=iid, tf=tf, bar=bar)


def _to_order_event(item: OrderItem) -> OrderEvent | None:
    if not item.orderLinkId:
        return None

    order_id = Id.from_str(item.orderLinkId)
    status = item.orderStatus

    if status in ("New", "Untriggered"):
        return _to_order_posted(order_id, item)

    if status == "Cancelled":
        reason = (
            item.rejectReason
            if item.rejectReason not in _NORMAL_CANCEL_REASONS
            else None
        )
        return OrderCanceled(order_id=order_id, reason=reason)

    if status == "Rejected":
        reason = item.rejectReason or "Rejected by exchange"
        return OrderRejected(order_id=order_id, reason=reason)

    if status == "PartiallyFilled":
        return _to_order_amended(order_id, item)

    return None


def _to_order_posted(order_id: Id, item: OrderItem) -> OrderPosted:
    qty = Quantity(float(item.qty)) if item.qty else None
    price = (
        Price(float(item.price))
        if item.price and item.orderType == "Limit"
        else None
    )
    stop_price = (
        Price(float(item.triggerPrice))
        if item.triggerPrice and item.stopOrderType != ""
        else None
    )

    return OrderPosted(
        order_id=order_id,
        ext_id=item.orderId,
        qty=qty,
        price=price,
        stop_price=stop_price,
    )


def _to_order_amended(order_id: Id, item: OrderItem) -> OrderAmended | None:
    qty = Quantity(float(item.qty)) if item.qty else None
    price = (
        Price(float(item.price))
        if item.price and item.orderType == "Limit"
        else None
    )
    stop_price = (
        Price(float(item.triggerPrice))
        if item.triggerPrice and item.stopOrderType != ""
        else None
    )

    if qty is None and price is None and stop_price is None:
        return None

    return OrderAmended(
        order_id=order_id,
        qty=qty,
        price=price,
        stop_price=stop_price,
    )


def _to_order_filled(item: ExecutionItem) -> OrderFilled | None:
    if item.execType != "Trade" or not item.orderLinkId:
        return None

    order_id = Id.from_str(item.orderLinkId)
    fill = Fill(
        time=from_bybit_time(item.execTime),
        side=_from_bybit_side(item.side),
        price=Price(float(item.execPrice)),
        qty=Quantity(float(item.execQty)),
        commission=Amount(float(item.execFee)),
        id=Id.new(),
        order_id=order_id,
        ext_id=item.execId,
    )

    return OrderFilled(order_id=order_id, fill=fill)


def _to_domain_order(cat: Category, item: OrderItem) -> AnyOrder | None:
    order_id = Id.from_str(item.orderLinkId) if item.orderLinkId else Id.new()
    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    side = _from_bybit_side(item.side)
    qty = Quantity(float(item.qty))
    status = _from_bybit_order_status(item.orderStatus)
    is_stop = bool(item.triggerPrice and float(item.triggerPrice) > 0)

    if is_stop and item.orderType == "Market":
        return StopOrder(
            id=order_id,
            iid=iid,
            side=side,
            qty=qty,
            stop_price=Price(float(item.triggerPrice)),
            reduce_only=item.reduceOnly,
            fills=[],
            ext_id=item.orderId,
            status=status,
        )

    if is_stop and item.orderType == "Limit":
        return StopLimitOrder(
            id=order_id,
            iid=iid,
            side=side,
            qty=qty,
            stop_price=Price(float(item.triggerPrice)),
            exec_price=Price(float(item.price)),
            reduce_only=item.reduceOnly,
            tif=_from_bybit_tif(item.timeInForce),
            fills=[],
            ext_id=item.orderId,
            status=status,
        )

    if item.orderType == "Limit":
        return LimitOrder(
            id=order_id,
            iid=iid,
            side=side,
            qty=qty,
            price=Price(float(item.price)),
            reduce_only=item.reduceOnly,
            tif=_from_bybit_tif(item.timeInForce),
            fills=[],
            ext_id=item.orderId,
            status=status,
        )

    if item.orderType == "Market":
        return MarketOrder(
            id=order_id,
            iid=iid,
            side=side,
            qty=qty,
            reduce_only=item.reduceOnly,
            fills=[],
            ext_id=item.orderId,
            status=status,
        )

    return None


def _from_bybit_order_status(status: str) -> OrderStatus:
    if status in ("New", "Untriggered"):
        return OrderStatus.POSTED

    if status == "PartiallyFilled":
        return OrderStatus.PARTIAL

    if status == "Filled":
        return OrderStatus.FILLED

    if status == "Cancelled":
        return OrderStatus.CANCELED

    if status == "Rejected":
        return OrderStatus.REJECTED

    raise ValueError(f"Unknown Bybit orderStatus: {status}")


def _to_domain_position(
    cat: Category,
    item: PositionItem,
) -> Position | None:
    size = float(item.size)
    if size <= 0.0 or not item.side:
        return None

    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    direction = Direction.LONG if item.side == "Buy" else Direction.SHORT

    return Position(
        iid=iid,
        dir=direction,
        qty=Quantity(size),
        avg_price=Price(float(item.avgPrice)),
    )


def _to_position_event(item: PositionItem) -> PositionEvent | None:
    cat = _from_bybit_category(item.category)
    iid = InstrumentId(Exchange.BYBIT, cat, Ticker(item.symbol))
    size = float(item.size)

    if size <= 0.0 or not item.side:
        return PositionClosed(iid=iid)

    direction = Direction.LONG if item.side == "Buy" else Direction.SHORT
    pos = Position(
        iid=iid,
        dir=direction,
        qty=Quantity(size),
        avg_price=Price(float(item.avgPrice)),
    )

    return PositionUpdated(position=pos)


_BYBIT_TIF: dict[TimeInForce, str] = {
    TimeInForce.GTC: "GTC",
    TimeInForce.IOC: "IOC",
    TimeInForce.FOK: "FOK",
    TimeInForce.POST_ONLY: "PostOnly",
}

_FROM_BYBIT_TIF: dict[str, TimeInForce] = {
    "GTC": TimeInForce.GTC,
    "IOC": TimeInForce.IOC,
    "FOK": TimeInForce.FOK,
    "PostOnly": TimeInForce.POST_ONLY,
}

_FROM_BYBIT_TF: dict[str, TimeFrame] = {
    "1": TimeFrame.M1,
    "5": TimeFrame.M5,
    "15": TimeFrame.M15,
    "60": TimeFrame.H1,
    "240": TimeFrame.H4,
    "D": TimeFrame.DAY,
    "W": TimeFrame.WEEK,
    "M": TimeFrame.MONTH,
}

_FROM_BYBIT_CATEGORY: dict[str, Category] = {
    "spot": Category.SPOT,
    "linear": Category.PERPETUAL,
}

_CURRENCIES: dict[str, Currency] = {c.value: c for c in Currency}

_NORMAL_CANCEL_REASONS = (
    "",
    "EC_NoError",
    "EC_PerCancelRequest",
    "CancelByUser",
)
