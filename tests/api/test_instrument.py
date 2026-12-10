# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.sdk.instrument import Instrument
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.runtime.context import Context
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from tests._dataset import btcusdt


@pytest.fixture
def populated_ctx(tmp_ctx: Context) -> Context:
    storage = InstrumentsStorage(tmp_ctx.wsp.dirs.instruments)
    storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.PERPETUAL),
        [btcusdt.PERPETUAL_INFO],
    )
    storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT),
        [btcusdt.SPOT_INFO],
    )

    sber_info = InstrumentInfo(
        provider=Provider.BYBIT,
        iid=InstrumentId.parse("MOEX.SHARE.SBER"),
        name="Sberbank",
        currency="RUB",
        price_step=Price(0.01),
        quantity_step=Quantity(1),
        raw_info={"symbol": "SBER"},
    )
    storage.save(
        InstrumentsKey(Provider.BYBIT, Exchange.MOEX, Category.SHARE),
        [sber_info],
    )
    return tmp_ctx


def test_instrument_get_by_str_iid_and_provider_resolution(
    populated_ctx: Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert Instrument.get("BYBIT.PERPETUAL.BTCUSDT") == btcusdt.PERPETUAL_INFO
    assert (
        Instrument.get(btcusdt.SPOT_IID, provider=Provider.BYBIT)
        == btcusdt.SPOT_INFO
    )

    sber = Instrument.get("MOEX.SHARE.SBER")
    assert sber.name == "Sberbank"

    monkeypatch.setattr(
        type(populated_ctx.wsp.cfg.data),
        "provider",
        property(lambda self: None),
    )
    with pytest.raises(ValueError, match="Cannot resolve data provider"):
        Instrument.get("MOEX.SHARE.SBER")


def test_instrument_search_with_filters(populated_ctx: Context) -> None:
    btc_results = Instrument.search("BTC")
    assert len(btc_results) == 2

    spot_results = Instrument.search(
        "BTC",
        provider=Provider.BYBIT,
        exchange=Exchange.BYBIT,
        category=Category.SPOT,
    )
    assert spot_results == [btcusdt.SPOT_INFO]
