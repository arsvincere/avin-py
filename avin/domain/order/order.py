# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.id import Id
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.market.side import Side
from avin.domain.order.limit import LimitOrder
from avin.domain.order.market import MarketOrder
from avin.domain.order.order_status import OrderStatus
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.domain.order.time_in_force import TimeInForce

type AnyOrder = MarketOrder | LimitOrder | StopOrder | StopLimitOrder


class Order:
    @staticmethod
    def market(
        iid: InstrumentId,
        side: Side,
        qty: Quantity,
        reduce_only: bool = False,
    ) -> MarketOrder:
        return MarketOrder(
            id=Id.new(),
            iid=iid,
            side=side,
            qty=qty,
            reduce_only=reduce_only,
            fills=[],
            broker_id=None,
            status=OrderStatus.NEW,
        )

    @staticmethod
    def limit(
        iid: InstrumentId,
        side: Side,
        qty: Quantity,
        price: Price,
        reduce_only: bool = False,
        tif: TimeInForce = TimeInForce.GTC,
    ) -> LimitOrder:
        return LimitOrder(
            id=Id.new(),
            iid=iid,
            side=side,
            qty=qty,
            price=price,
            reduce_only=reduce_only,
            tif=tif,
            fills=[],
            broker_id=None,
            status=OrderStatus.NEW,
        )

    @staticmethod
    def stop(
        iid: InstrumentId,
        side: Side,
        qty: Quantity,
        stop_price: Price,
        reduce_only: bool = False,
    ) -> StopOrder:
        return StopOrder(
            id=Id.new(),
            iid=iid,
            side=side,
            qty=qty,
            stop_price=stop_price,
            reduce_only=reduce_only,
            fills=[],
            broker_id=None,
            status=OrderStatus.NEW,
        )

    @staticmethod
    def stop_limit(
        iid: InstrumentId,
        side: Side,
        qty: Quantity,
        stop_price: Price,
        exec_price: Price,
        reduce_only: bool = False,
        tif: TimeInForce = TimeInForce.GTC,
    ) -> StopLimitOrder:
        return StopLimitOrder(
            id=Id.new(),
            iid=iid,
            side=side,
            qty=qty,
            stop_price=stop_price,
            exec_price=exec_price,
            reduce_only=reduce_only,
            tif=tif,
            fills=[],
            broker_id=None,
            status=OrderStatus.NEW,
        )
