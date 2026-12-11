# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.event.protocol import EventSink
from avin.gateway.bybit.gateway import BybitGateway
from avin.gateway.config import BybitConfig, GatewayConfig, TBankConfig
from avin.gateway.protocol import Gateway


class GatewayFactory:
    @staticmethod
    def create(cfg: GatewayConfig, sink: EventSink) -> Gateway:
        match cfg:
            case BybitConfig(api_key=key, api_secret=secret):
                return BybitGateway(api_key=key, api_secret=secret, sink=sink)

            case TBankConfig(token=_token):
                raise NotImplementedError()
