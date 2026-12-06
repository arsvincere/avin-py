# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.asset.asset import AnyAsset
from avin.domain.asset.perpetual import Perpetual
from avin.domain.asset.spot import Spot
from avin.domain.chart.chart import Chart
from avin.domain.command.market import SubscribeBars, UnsubscribeBars
from avin.domain.event.bar import BarEvent
from avin.domain.event.event import MarketEvent
from avin.domain.instrument.category import Category
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.gateway.protocol import MarketDataGateway
from avin.service.facade import Service


class MarketDataEngine:
    def __init__(
        self,
        gateway: MarketDataGateway,
        service: Service,
    ) -> None:
        self._gateway = gateway
        self._service = service
        self._assets: dict[InstrumentId, AnyAsset] = {}
        self._subscriptions: set[tuple[InstrumentId, TimeFrame]] = set()

    @property
    def assets(self) -> list[AnyAsset]:
        return list(self._assets.values())

    def get_asset(self, iid: InstrumentId) -> AnyAsset:
        existing = self._assets.get(iid)
        if existing is not None:
            return existing

        # TODO: если провайдера нет у биржи - значит искать его надо в
        # конфиге...
        provider = iid.exchange.provider()
        if provider is None:
            raise ValueError(
                f"No data provider for exchange '{iid.exchange}'"
            )

        # TODO: обновление кеша инструментов
        info = self._service.instruments.get_instrument(provider, iid)
        asset = _create_asset(info)
        self._assets[iid] = asset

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
            history = self._service.data.load_bars_last(
                asset.info, tf, bars_count
            )
        except LookupError:
            # TODO: ну в лог что ли хотя бы написать... ну не должно быть
            # такого... если пользователь работает с инструментом то
            # по нему 100% есть данные... если пользователь осел и забыл
            # их скачать - надо ему напомнить хотя бы а не все тащить
            # с адаптера...
            history = []

        if history:
            tail_begin = tf.end_frame(history[-1].t)
            tail = await self._gateway.fetch_bars(
                iid,
                tf,
                TimeRange(tail_begin, now),
            )
            bars = [*history, *tail][-bars_count:]
        else:
            # TODO: tf.nanos * bars_count  - это на крипте ок... но в MOEX
            # баров по этой формуле будет загружено меньше чем bars_count
            # но для v0.1 пойдет... на троечку.
            begin = Time(now.ts - tf.nanos * bars_count)
            bars = await self._gateway.fetch_bars(
                iid,
                tf,
                TimeRange(begin, now),
            )

        chart = Chart(iid, tf, bars)
        asset.set_chart(chart)

        return chart

    async def load_chart_range(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
        tr: TimeRange,
    ) -> Chart:
        asset = self.get_asset(iid)
        bars = self._service.data.load_bars_range(asset.info, tf, tr)
        chart = Chart(iid, tf, bars)
        # TODO: хммм... этот метод опять же делает движок непригодным для
        # бэктестера... бектестер должен загрузить данные но не ложить их в
        # ассеты... а создать из них искусственный стрим...
        # Я пока не понимаю, это этот движок сделан не правильно, или
        # для бэктестера надо свой BackDataEngine делать..?
        asset.set_chart(chart)

        return chart

    async def subscribe_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
    ) -> None:
        key = (iid, tf)
        if key in self._subscriptions:
            return

        self._subscriptions.add(key)
        # NOTE: вот тут не понимаю, это будет в итоге вызывающий код
        # ждать ответа по подписке? И блин бред - у интефейса верхнего
        # уровня сигнатура на подписку по одному инструменту, а адаптер
        # умеет хавать списки... аллокации списков из одного элемента...
        # нет тут что то определенно не так. Возможно нужно 2 метода...
        # а возможно этот метод должен принимать list[SubscribeBars]...
        # нафига верхнеуровневый (относительно адаптера) движок работает
        # с более примитивной структурой - голые аргументы iid, tf..
        await self._gateway.subscribe_bars([SubscribeBars(iid, tf)])

    async def unsubscribe_bars(
        self,
        iid: InstrumentId,
        tf: TimeFrame,
    ) -> None:
        key = (iid, tf)
        if key not in self._subscriptions:
            return
        # NOTE: аналогично subscribe_bars - дичь.
        # терминал будет оперировать командами а не парами iid tf,
        # Нафига делали domain/commmand - не для одного адаптера, а как
        # раз как дто для передачи. И этот key... ну блин давай __hash__
        # сделаем для UnsubscribeBars и SubscribeBars... или приличный
        # метод .key() а не вот это вот жонглирование примитивными типами...
        # мы не сторедж и не адаптер пишем...
        self._subscriptions.discard(key)
        await self._gateway.unsubscribe_bars([UnsubscribeBars(iid, tf)])

    def on_event(self, event: MarketEvent) -> None:
        match event:
            case BarEvent(iid=iid, tf=tf, bar=bar):
                asset = self._assets.get(iid)
                if asset is None or not asset.has_chart(tf):
                    # TODO: это еще что за дичь!!!! это как это сюда мы
                    # должны попасть? В следствии какой дыры в коде такое
                    # возможно? И молчаливый ретурн - худший выбор. Схера ли
                    # дальше продолжит жить подписка и прилетать бары для
                    # графика которого нет! Это тихий баг!!!
                    return

                asset.chart(tf).add(bar)


def _create_asset(info: InstrumentInfo) -> AnyAsset:
    if info.category is Category.SPOT:
        return Spot(info)

    if info.category is Category.PERPETUAL:
        return Perpetual(info)

    raise ValueError(f"Unsupported asset category: {info.category}")
