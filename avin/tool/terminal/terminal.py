# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import asyncio
import contextlib
from collections.abc import Callable

from avin.domain.account.account import Account
from avin.domain.asset.asset import AnyAsset
from avin.domain.chart.chart import Chart
from avin.domain.command.order import OrderCommand
from avin.domain.event.market import MarketEvent
from avin.domain.event.order import OrderEvent
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time.timeframe import TimeFrame
from avin.engine.execution import ExecutionEngine
from avin.engine.market_data import MarketDataEngine
from avin.gateway.protocol import ExecutionGateway, MarketDataGateway
from avin.service.facade import Service

type AnyEvent = MarketEvent | OrderEvent


class Terminal:
    def __init__(
        self,
        market_gateway: MarketDataGateway,
        execution_gateway: ExecutionGateway,
        service: Service,
        account: Account,
        default_tf: TimeFrame,
        bars_count: int,
        on_event: Callable[[AnyEvent], None] | None = None,
    ) -> None:
        # TODO: ну тут дичи больше... откуда? от кого терминал получит
        # MarketDataGateway & ExecutionGateway? Терминал это верхний уровень..
        # значит вызывающий его - еще более верхний... и значит этот
        # пиздец каакой верхний должен спуститься в преисподню адаптеров и
        # достать от туда нужный? Бред. Я думаю нужен какой то енум в домене
        # перечисление доступный площадок... какой нибудь Venue, а терминал
        # по нему матчится и уже достает нужный гейт. Чтобы в гуи импортить
        # только доменный енум Venue и в событиях гуи его указывать...
        # через гуи же должен быть способ изменить текущую площадку с бабита
        # на моекс...
        # Пока тут совершенно не понятно откуда он возьмет Account??? он
        # должен получить максимум аккаунт нейм и по нему найти аккаунт...
        # или вообще через гетевей его получить в случае тбанка, там
        # аккаунтов может быть несколько у одного человека...
        # дефаулт таймфрейм тоже откуда нахуй ему взяться в конструкторе...
        # это терминал знает дефаулт таймфрейм... опять же из конфига...
        # а конфиг получает из Context, а вот контекст принять на вход -
        # вот это мне кажется правильная история для терминала. Зная
        # контекст он дальше сам поднимет все что надо... и сервис в
        # контексте тоже уже есть.
        self._market_gw = market_gateway
        self._exec_gw = execution_gateway
        self._market = MarketDataEngine(market_gateway, service)
        self._execution = ExecutionEngine(execution_gateway, account)
        self._default_tf = default_tf
        self._bars_count = bars_count
        self._on_event = on_event

        # TODO: self._active_watchlist: Watchlist нужен!
        self._active_iid: InstrumentId | None = None
        self._active_tf: TimeFrame = default_tf
        self._tasks: list[asyncio.Task[None]] = []

    @property
    def account(self) -> Account:
        return self._execution.account

    @property
    def active_asset(self) -> AnyAsset | None:
        if self._active_iid is None:
            # TODO: сомнительная история... терминалу лучше бы загрузиться с
            # готовым дефолтным вотчлистом из конфига, и поставить активным
            # первый инструмент в нем. А в будущем хранить стейт на винте, но
            # не все подряд, не выставленные ордера, а именно то в каком
            # состоянии его закрыл юзер.
            return None
        return self._market.get_asset(self._active_iid)

    @property
    def active_chart(self) -> Chart | None:
        asset = self.active_asset
        if asset is None or not asset.has_chart(self._active_tf):
            # NOTE: аналогично active_asset - тупое состояние для терминала...
            # виджет графика всегда есть в гуи терминале... виджет вотчлиста
            # тоже всегда есть в гуи... значит терминал должен давать
            # какой то разумный дефолт, чтобы гуи рисовало что то конкретное
            # а не черный экран. Чем больше None - тем больше головная боль,
            # а что делать если там нон, и вся логика начинает быть костылями
            # вместо прямого последователного выполнения
            return None
        return asset.chart(self._active_tf)

    async def start(self) -> None:
        await self._market_gw.connect()
        if self._exec_gw is not self._market_gw:
            await self._exec_gw.connect()

        await self._execution.sync()

        self._tasks = [
            asyncio.create_task(self._market_loop(), name="terminal-market"),
            asyncio.create_task(self._exec_loop(), name="terminal-exec"),
        ]

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
        self._tasks.clear()

        await self._market_gw.disconnect()
        if self._exec_gw is not self._market_gw:
            await self._exec_gw.disconnect()

    async def select(
        self,
        iid: InstrumentId,
        tf: TimeFrame | None = None,
    ) -> Chart:
        target_tf = tf or self._active_tf
        self._active_iid = iid
        self._active_tf = target_tf

        chart = await self._market.load_chart(
            iid, target_tf, self._bars_count
        )
        # TODO: вот опять тут await... ну в моем идеальном мире не ждем
        # мы этого... сразу отдаем график... а подписка потом отработает
        # и посыпет эвентами... как то по другому тут надо... task может
        # создавать какой то...
        await self._market.subscribe_bars(iid, target_tf)

        return chart

    async def send(self, cmd: OrderCommand) -> None:
        await self._execution.execute(cmd)

    async def _market_loop(self) -> None:
        async for event in self._market_gw.market_events():
            self._market.on_event(event)
            if self._on_event is not None:
                self._on_event(event)

    async def _exec_loop(self) -> None:
        async for event in self._exec_gw.execution_events():
            # TODO: нейминг пизда! self._on_event & self._execution.on_event..
            processed = self._execution.on_event(event)
            # TODO: дичь
            # вот этот self._on_event надо колбэком что ли обозвать, и то
            # понятнее будет... но вообще помоему он тут вообще нахуй не нужен
            # elm архитектура прекрасно обходится без каких либо колбэков,
            # прямой поток выполнения, с очевидными ветками в зависимости от
            # Message от гуи.
            if self._on_event is not None:
                self._on_event(processed)
