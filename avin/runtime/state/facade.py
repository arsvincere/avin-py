# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Callable

from avin.domain.account.account import Account
from avin.domain.asset.asset import AnyAsset
from avin.domain.instrument.instrument_id import InstrumentId
from avin.runtime.state.account import AccountState
from avin.runtime.state.asset import AssetState

type AssetEvictCallback = Callable[[InstrumentId, AnyAsset], None]


class State:
    def __init__(
        self,
        *,
        max_assets: int | None = None,
        account: Account | None = None,
        on_asset_evict: AssetEvictCallback | None = None,
    ) -> None:
        self._account = AccountState(account)
        self._asset = AssetState(
            max_assets=max_assets,
            on_evict=on_asset_evict,
            can_evict=self._can_evict_asset,
        )

    @property
    def account(self) -> AccountState:
        return self._account

    @property
    def asset(self) -> AssetState:
        return self._asset

    def clear(self) -> None:
        self._asset.clear()
        self._account.clear()

    def _can_evict_asset(
        self,
        iid: InstrumentId,
        _asset: AnyAsset,
    ) -> bool:
        pos = self._account.position(iid)
        orders = self._account.orders_for(iid)

        return pos is not None and not orders
