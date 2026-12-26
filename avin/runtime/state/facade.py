# ┌─  AVIN ─────────────────────────────────────────────────────────────────┐
# │  Understand the market before trading it.                                │
# └────────────────────────────────────────────────────── https://avin.info ─┘

from avin.runtime.state.asset import AssetState
from avin.runtime.state.gateway import GatewayState
from avin.runtime.state.indicator import IndicatorState
from avin.runtime.state.subscription import SubscriptionState


class State:
    def __init__(
        self,
        *,
        max_assets: int | None = None,
    ) -> None:
        self._asset_state = AssetState(max_assets=max_assets)
        self._indicator_state = IndicatorState()
        self._subscription_state = SubscriptionState()
        self._gateway_state = GatewayState()

    @property
    def asset(self) -> AssetState:
        return self._asset_state

    @property
    def indicator(self) -> IndicatorState:
        return self._indicator_state

    @property
    def subscription(self) -> SubscriptionState:
        return self._subscription_state

    @property
    def gateway(self) -> GatewayState:
        return self._gateway_state

    def clear(self) -> None:
        self._gateway_state.clear()
        self._subscription_state.clear()
        self._indicator_state.clear()
        self._asset_state.clear()
