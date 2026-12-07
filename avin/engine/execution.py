# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import logging
from collections.abc import Coroutine
from typing import Any

from avin.domain.account.account import Account
from avin.domain.account.position import Position
from avin.domain.command.order import (
    AmendOrder,
    CancelAllOrders,
    CancelOrder,
    CancelOrders,
    OrderCommand,
    PostOrder,
)
from avin.domain.event.order import (
    OrderAmended,
    OrderCanceled,
    OrderEvent,
    OrderFilled,
    OrderPosted,
    OrderRejected,
)
from avin.domain.id import Id
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.order.fill import Fill
from avin.domain.order.limit import LimitOrder
from avin.domain.order.order import AnyOrder
from avin.domain.order.stop import StopOrder
from avin.domain.order.stop_limit import StopLimitOrder
from avin.gateway.protocol import ExecutionGateway

log = logging.getLogger(__name__)


class ExecutionEngine:
    def __init__(
        self,
        gateway: ExecutionGateway,
        account: Account,
    ) -> None:
        self._gateway = gateway
        self._account = account
        self._new_orders: dict[Id, AnyOrder] = {}
        self._bg_tasks: set[asyncio.Task[Any]] = set()

    @property
    def account(self) -> Account:
        return self._account

    async def sync(self) -> None:
        balances = await self._gateway.fetch_balances()
        self._account.balances.clear()
        for money in balances:
            self._account.set_balance(money)

        orders = await self._gateway.fetch_open_orders()
        self._account.orders.clear()
        for order in orders:
            self._account.set_order(order)

    async def execute(self, cmd: OrderCommand) -> None:
        match cmd:
            case PostOrder(order=order):
                self._new_orders[order.id] = order
                try:
                    await self._gateway.post_order(cmd)
                except Exception:
                    self._new_orders.pop(order.id, None)
                    raise

            case AmendOrder():
                await self._gateway.amend_order(cmd)

            case CancelOrder():
                await self._gateway.cancel_order(cmd)

            case CancelOrders(iid=iid):
                targets = [
                    o for o in self._account.orders.values() if o.iid == iid
                ]
                for order in targets:
                    await self._gateway.cancel_order(CancelOrder(order))

            case CancelAllOrders():
                for order in tuple(self._account.orders.values()):
                    await self._gateway.cancel_order(CancelOrder(order))

    def process(self, event: OrderEvent) -> OrderEvent | None:
        match event:
            case OrderPosted(
                order_id=oid,
                ext_id=ext_id,
                qty=qty,
                price=price,
                stop_price=stop_price,
            ):
                return self._on_posted(oid, ext_id, qty, price, stop_price)

            case OrderAmended(
                order_id=oid,
                qty=qty,
                price=price,
                stop_price=stop_price,
            ):
                if not self._on_amended(oid, qty, price, stop_price):
                    return None
                return event

            case OrderFilled(order_id=oid, fill=fill):
                if not self._on_filled(oid, fill):
                    return None
                return event

            case OrderCanceled(order_id=oid):
                if not self._on_canceled(oid):
                    return None
                return event

            case OrderRejected(order_id=oid):
                if not self._on_rejected(oid):
                    return None
                return event

    def _on_posted(
        self,
        order_id: Id,
        ext_id: str,
        qty: Quantity | None,
        price: Price | None,
        stop_price: Price | None,
    ) -> OrderPosted | OrderAmended | None:
        new_order = self._new_orders.pop(order_id, None)
        if new_order is not None:
            new_order.post(ext_id)
            self._account.set_order(new_order)
            return OrderPosted(
                order_id=order_id,
                ext_id=ext_id,
                qty=qty,
                price=price,
                stop_price=stop_price,
            )

        active = self._account.order(order_id)
        if active is None:
            self._handle_desync(order_id, "OrderPosted")
            return None

        _apply_amend(active, qty, price, stop_price)
        return OrderAmended(
            order_id=order_id,
            qty=qty,
            price=price,
            stop_price=stop_price,
        )

    def _on_amended(
        self,
        order_id: Id,
        qty: Quantity | None,
        price: Price | None,
        stop_price: Price | None,
    ) -> bool:
        active = self._account.order(order_id)
        if active is None:
            self._handle_desync(order_id, "OrderAmended")
            return False

        _apply_amend(active, qty, price, stop_price)
        return True

    def _on_filled(self, order_id: Id, fill: Fill) -> bool:
        order = self._find_order(order_id)
        if order is None:
            self._handle_desync(order_id, "OrderFilled")
            return False

        order.apply_fill(fill)
        self._apply_fill_to_position(order, fill)

        if order.is_closed:
            self._new_orders.pop(order_id, None)
            self._account.remove_order(order_id)

        return True

    def _on_canceled(self, order_id: Id) -> bool:
        order = self._find_order(order_id)
        if order is None:
            self._handle_desync(order_id, "OrderCanceled")
            return False

        order.cancel()
        self._new_orders.pop(order_id, None)
        self._account.remove_order(order_id)
        return True

    def _on_rejected(self, order_id: Id) -> bool:
        order = self._find_order(order_id)
        if order is None:
            self._handle_desync(order_id, "OrderRejected")
            return False

        order.reject()
        self._new_orders.pop(order_id, None)
        self._account.remove_order(order_id)
        return True

    def _apply_fill_to_position(self, order: AnyOrder, fill: Fill) -> None:
        current = self._account.position(order.iid)
        if current is None:
            new_pos = Position.from_fill(order.iid, fill)
            self._account.set_position(new_pos)
            return

        updated = current.apply_fill(fill)
        if updated is None:
            self._account.remove_position(order.iid)
        else:
            self._account.set_position(updated)

    def _find_order(self, order_id: Id) -> AnyOrder | None:
        order = self._account.order(order_id)
        if order is not None:
            return order

        return self._new_orders.get(order_id)

    def _handle_desync(self, order_id: Id, event_name: str) -> None:
        log.error(
            f"Order {order_id} not found on {event_name}, syncing account"
        )
        self._spawn(self._sync_safe())

    async def _sync_safe(self) -> None:
        try:
            await self.sync()
        except Exception as exc:
            log.error(f"Account sync failed after desync: {exc}")

    def _spawn(self, coro: Coroutine[Any, Any, None]) -> None:
        task = asyncio.create_task(coro)
        self._bg_tasks.add(task)
        task.add_done_callback(self._bg_tasks.discard)


def _apply_amend(
    order: AnyOrder,
    qty: Quantity | None,
    price: Price | None,
    stop_price: Price | None,
) -> None:
    new_qty = qty if qty is not None and qty != order.qty else None

    match order:
        case LimitOrder():
            new_price = (
                price if price is not None and price != order.price else None
            )
            if new_qty is not None or new_price is not None:
                order.amend(qty=new_qty, price=new_price)

        case StopOrder():
            new_stop = (
                stop_price
                if stop_price is not None and stop_price != order.stop_price
                else None
            )
            if new_qty is not None or new_stop is not None:
                order.amend(qty=new_qty, stop_price=new_stop)

        case StopLimitOrder():
            new_stop = (
                stop_price
                if stop_price is not None and stop_price != order.stop_price
                else None
            )
            new_exec = (
                price
                if price is not None and price != order.exec_price
                else None
            )
            if (
                new_qty is not None
                or new_stop is not None
                or new_exec is not None
            ):
                order.amend(
                    qty=new_qty,
                    stop_price=new_stop,
                    exec_price=new_exec,
                )
