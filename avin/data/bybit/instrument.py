# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

"""
-- spot example -------------------------------------------------------------
{
'symbolId': 10,
'symbol': 'ETHUSDT',
'baseCoin': 'ETH',
'quoteCoin': 'USDT',
'innovation': '0',
'status': 'Trading',
'marginTrading': 'utaOnly',
'stTag': '0',
'lotSizeFilter': {
    'basePrecision': '0.00001',
    'quotePrecision': '0.0000001',
    'minOrderQty': '0.00001',
    'maxOrderQty': '8118',
    'minOrderAmt': '5',
    'maxOrderAmt': '7000000',
    'maxLimitOrderQty': '8118',
    'maxMarketOrderQty': '2706',
    'postOnlyMaxLimitOrderSize': '40590'
},
'priceFilter': {
    'tickSize': '0.01'
},
'riskParameters': {
    'priceLimitRatioX': '0.005',
    'priceLimitRatioY': '0.01'
},
'symbolType': '',
'xstockMultiplier': '1'
}

-- perpetual example --------------------------------------------------------
{
'symbol': 'BTCUSDT',                - биржевой тикер инструмента
'contractType': 'LinearPerpetual',  - тип дериватива
'status': 'Trading',                - статус торгов:
                                      Trading, PreLaunch, Settling,
                                      Delivering, Closed
'baseCoin': 'BTC',                  - базовый актив
'quoteCoin': 'USDT',                - валюта котировки
'launchTime': '1584230400000',      - время начала торгов ts milliseconds
'deliveryTime': '0',                - время экспирации (Unix timestamp в мс).
                                      Для бессрочных фьючерсов всегда '0'
'deliveryFeeRate': '',              - комиссия за экспирацию
'priceScale': '2', '                - количество знаков после запятой в цене
leverageFilter': {
    'minLeverage': '1',             - минимальное кредитное плечо
    'maxLeverage': '150.00',        - максимальное кредитное плечо
    'leverageStep': '0.01'          - шаг изменения плеча
},
'priceFilter': {
    'minPrice': '0.10',             - минимально возможная цена в заявке
    'maxPrice': '1999999.80',       - максимально возможная цена в заявке
    'tickSize': '0.10'              - шаг цены
},
'lotSizeFilter': {
    'maxOrderQty': '1500.000',      - максимальный объем лимитного ордера
    'minOrderQty': '0.001',         - минимальный объем одного ордера
    'qtyStep': '0.001',             - шаг объема
    'postOnlyMaxOrderQty': '1500.0',- максимальный объем для мейкер заявок
    'maxMktOrderQty': '150.000',    - максимальный объем рыночного ордера
    'minNotionalValue': '5'         - минимальная сумма ордера в валюте
},
'unifiedMarginTrade': True,         - доступен ли инструмент в Едином торговом
                                      аккаунте (UTA)
'fundingInterval': 480,             - интервал начисления фандинга в минутах
'settleCoin': 'USDT',               - валюта расчетов, маржи и прибыли/убытка
'copyTrading': 'both',              - поддержка копитрейдинга
'upperFundingRate': '0.00333',      - верхний лимит ставки фандинга (+0.333%)
'lowerFundingRate': '-0.00333',     - нижний лимит ставки фандинга (-0.333%)
'isPreListing': False,              - является ли контракт премаркетом
'preListingInfo': None,             - детали премаркета если isPreListing=True
'riskParameters': {
    'priceLimitRatioX': '0.01',     - коэффициент лимита отклонения цены для
                                      ордеров
                                      (1% от цены маркировки/последней сделки)
    'priceLimitRatioY': '0.02'      - расширенный коэффициент отклонения цены
},
'displayName': 'BTCUSDT',           — имя для отображения в интерфейсе биржи
'symbolType': '',                   — спецтип символа например, метка
                                      инновационной зоны или премаркета
'forbidUplWithdrawal': False,       - запрещено ли использовать
                                      нереализованную прибыль (uPnL) по этому
                                      контракту как маржу/для вывода
'symbolId': 5,                      — внутренний числовой ID инструмента
'fullName': 'Bitcoin',              — полное название базового актива
'marketRegion': '',                 — региональная привязка
'underlyingTicker': '',             - базовый тикер
'tags': []                          — теги/метки инструмента от биржи
}
"""

from __future__ import annotations

import logging

from pybit.unified_trading import HTTP

import avin.data.bybit.mapper as mapper
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange

log = logging.getLogger(__name__)


class BybitInstrument:
    def __init__(self) -> None:
        self._session = HTTP(testnet=False)

    def fetch_crypto(self) -> InstrumentPack:
        log.debug("Bybit fetching cryptos")

        raw_cryptos = self._fetch_raw_crypto()
        instruments = mapper.crypto_to_instrument(raw_cryptos)

        pack = InstrumentPack(
            provider=DataProvider.BYBIT,
            exchange=Exchange.BYBIT,
            category=Category.CRYPTO,
            instruments=instruments,
        )

        return pack

    def fetch_perpetual(self) -> InstrumentPack:
        log.debug("Bybit fetching perpetuals")

        raw_perpetuals = self._fetch_raw_perpetual()
        instruments = mapper.perpetual_to_instrument(raw_perpetuals)

        pack = InstrumentPack(
            provider=DataProvider.BYBIT,
            exchange=Exchange.BYBIT,
            category=Category.PERPETUAL,
            instruments=instruments,
        )

        return pack

    def _fetch_raw_crypto(self) -> list[dict]:
        cryptos = []
        params = {
            "category": mapper.to_bybit_category(Category.CRYPTO),
        }

        response = self._session.get_instruments_info(**params)
        if not isinstance(response, dict):
            raise RuntimeError(
                f"Unexpected Bybit response type: {type(response)}"
            )

        ret_code = response.get("retCode")
        if ret_code != 0:
            ret_msg = response.get("retMsg", "Unknown error")
            raise RuntimeError(f"Bybit API error ({ret_code}): {ret_msg}")

        result = response["result"]
        for item in result.get("list", []):
            if item.get("status") != "Trading":
                continue
            cryptos.append(item)

        return cryptos

    def _fetch_raw_perpetual(self) -> list[dict]:
        perpetuals = []
        params = {
            "category": mapper.to_bybit_category(Category.PERPETUAL),
            "limit": 1000,
        }
        cursor = ""

        while True:
            if cursor:
                params["cursor"] = cursor

            response = self._session.get_instruments_info(**params)
            if not isinstance(response, dict):
                raise RuntimeError(
                    f"Unexpected Bybit response type: {type(response)}"
                )

            ret_code = response.get("retCode")
            if ret_code != 0:
                ret_msg = response.get("retMsg", "Unknown error")
                raise RuntimeError(f"Bybit API error ({ret_code}): {ret_msg}")

            result = response["result"]
            for item in result.get("list", []):
                if item.get("status") != "Trading":
                    continue
                if item.get("contractType") != "LinearPerpetual":
                    continue
                perpetuals.append(item)

            cursor = result.get("nextPageCursor", "")
            if not cursor:
                break

        return perpetuals
