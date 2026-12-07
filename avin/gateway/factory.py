# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.gateway.bybit.gateway import BybitGateway
from avin.gateway.config import BybitConfig, GatewayConfig, TBankConfig
from avin.gateway.protocol import ExecutionGateway, MarketDataGateway


class GatewayFactory:
    @staticmethod
    def market_data(cfg: GatewayConfig) -> MarketDataGateway:
        match cfg:
            case BybitConfig(api_key=key, api_secret=secret):
                return BybitGateway(api_key=key, api_secret=secret)

            case TBankConfig(token=_token):
                raise NotImplementedError()

    @staticmethod
    def execution(cfg: GatewayConfig) -> ExecutionGateway:
        match cfg:
            case BybitConfig(api_key=key, api_secret=secret):
                if not key or not secret:
                    raise ValueError(
                        "Bybit API credentials are required for execution"
                    )
                return BybitGateway(api_key=key, api_secret=secret)

            case TBankConfig(token=_token):
                raise NotImplementedError()
