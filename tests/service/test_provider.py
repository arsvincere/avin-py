# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from unittest.mock import MagicMock

import avin.service.provider as provider_mod
import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.timeframe import TimeFrame
from avin.service.provider import DataProvider


def _instrument(provider: Provider = Provider.BYBIT) -> InstrumentInfo:
    iid_str = (
        "BYBIT.PERPETUAL.BTCUSDT"
        if provider is Provider.BYBIT
        else "MOEX.SHARE.SBER"
    )
    return InstrumentInfo(
        provider=provider,
        iid=InstrumentId.parse(iid_str),
        name="TEST",
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={},
    )


def test_data_provider_bybit_delegation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    inst = _instrument(Provider.BYBIT)
    tr = TimeRange(Time.from_str("2025-01-01"), Time.from_str("2025-01-02"))
    expected_range = tr
    expected_packs = [MagicMock()]
    expected_bar_pack = MagicMock()

    monkeypatch.setattr(
        provider_mod.BybitProvider,
        "available_range",
        classmethod(lambda cls, i, md: expected_range),
    )
    monkeypatch.setattr(
        provider_mod.BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: expected_packs),
    )
    monkeypatch.setattr(
        provider_mod.BybitProvider,
        "fetch_bars",
        classmethod(lambda cls, i, tf, r: expected_bar_pack),
    )

    assert MarketData.BAR_1H in DataProvider.available_market_data(
        Provider.BYBIT
    )
    assert (
        DataProvider.available_range(inst, MarketData.BAR_1H)
        is expected_range
    )
    assert DataProvider.fetch_instruments(Provider.BYBIT) is expected_packs
    assert (
        DataProvider.fetch_bars(inst, TimeFrame.H1, tr) is expected_bar_pack
    )


@pytest.mark.parametrize("provider", [Provider.TBANK, Provider.MOEXALGO])
def test_data_provider_unimplemented_raises(provider: Provider) -> None:
    inst = _instrument(provider)
    tr = TimeRange(Time.from_str("2025-01-01"), Time.from_str("2025-01-02"))

    with pytest.raises(NotImplementedError):
        DataProvider.available_market_data(provider)

    with pytest.raises(NotImplementedError):
        DataProvider.available_range(inst, MarketData.BAR_1H)

    with pytest.raises(NotImplementedError):
        DataProvider.fetch_instruments(provider)

    with pytest.raises(NotImplementedError):
        DataProvider.fetch_bars(inst, TimeFrame.H1, tr)
