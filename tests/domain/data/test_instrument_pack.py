# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.ticker import Ticker
from avin.domain.price import Price
from avin.domain.quantity import Quantity


def _make_instrument(
    provider: DataProvider = DataProvider.TBANK,
    exchange: Exchange = Exchange.MOEX,
    category: Category = Category.SHARE,
    ticker: str = "SBER",
) -> InstrumentInfo:
    return InstrumentInfo(
        provider=provider,
        iid=InstrumentId(exchange, category, Ticker(ticker)),
        name=f"Test-name {ticker}",
        currency="RUB",
        price_step=Price(0.01),
        quantity_step=Quantity(1),
        raw_info={"ticker": ticker},
    )


class TestInstrumentPack:
    def test_new_valid_pack(self) -> None:
        inst1 = _make_instrument(ticker="SBER")
        inst2 = _make_instrument(ticker="GAZP")

        pack = InstrumentPack(
            provider=DataProvider.TBANK,
            exchange=Exchange.MOEX,
            category=Category.SHARE,
            instruments=[inst1, inst2],
        )

        assert pack.provider is DataProvider.TBANK
        assert pack.exchange is Exchange.MOEX
        assert pack.category is Category.SHARE
        assert len(pack) == 2
        assert list(pack) == [inst1, inst2]
        assert pack.instruments == [inst1, inst2]
        assert str(pack) == "InstrumentPack[tbank-moex-share, len=2]"

    def test_instruments_returns_defensive_copy(self) -> None:
        inst = _make_instrument()
        pack = InstrumentPack(
            DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [inst]
        )

        copied = pack.instruments
        copied.clear()

        assert len(pack) == 1

    def test_add_valid_instrument(self) -> None:
        inst1 = _make_instrument(ticker="SBER")
        inst2 = _make_instrument(ticker="GAZP")
        inst3 = _make_instrument(ticker="LKOH")

        pack = InstrumentPack(
            DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [inst1, inst2]
        )
        pack.add(inst3)

        assert len(pack) == 3
        assert pack.instruments == [inst1, inst2, inst3]

    def test_new_empty_raises_value_error(self) -> None:
        with pytest.raises(
            ValueError,
            match="InstrumentPack \\[T-Bank MOEX Share\\] cannot be empty",
        ):
            InstrumentPack(
                DataProvider.TBANK, Exchange.MOEX, Category.SHARE, []
            )

    def test_provider_mismatch_raises_value_error(self) -> None:
        wrong = _make_instrument(provider=DataProvider.MOEXALGO)

        with pytest.raises(ValueError, match="Instrument provider mismatch"):
            InstrumentPack(
                DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [wrong]
            )

    def test_exchange_mismatch_raises_value_error(self) -> None:
        wrong = _make_instrument(exchange=Exchange.BYBIT)

        with pytest.raises(ValueError, match="Instrument exchange mismatch"):
            InstrumentPack(
                DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [wrong]
            )

    def test_category_mismatch_raises_value_error(self) -> None:
        wrong = _make_instrument(category=Category.FUTURE)

        with pytest.raises(ValueError, match="Instrument category mismatch"):
            InstrumentPack(
                DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [wrong]
            )

    def test_add_mismatch_raises_value_error_and_does_not_mutate(
        self,
    ) -> None:
        valid = _make_instrument(category=Category.SHARE)
        wrong = _make_instrument(category=Category.FUTURE)

        pack = InstrumentPack(
            DataProvider.TBANK, Exchange.MOEX, Category.SHARE, [valid]
        )

        with pytest.raises(ValueError, match="Instrument category mismatch"):
            pack.add(wrong)

        assert len(pack) == 1

    @pytest.mark.parametrize(
        ("kwargs", "expected_msg"),
        [
            (
                {
                    "provider": "tbank",
                    "exchange": Exchange.MOEX,
                    "category": Category.SHARE,
                    "instruments": [_make_instrument()],
                },
                "Expected DataProvider",
            ),
            (
                {
                    "provider": DataProvider.TBANK,
                    "exchange": "moex",
                    "category": Category.SHARE,
                    "instruments": [_make_instrument()],
                },
                "Expected Exchange",
            ),
            (
                {
                    "provider": DataProvider.TBANK,
                    "exchange": Exchange.MOEX,
                    "category": "share",
                    "instruments": [_make_instrument()],
                },
                "Expected Category",
            ),
            (
                {
                    "provider": DataProvider.TBANK,
                    "exchange": Exchange.MOEX,
                    "category": Category.SHARE,
                    "instruments": ["not_an_instrument"],
                },
                "Expected InstrumentInfo",
            ),
        ],
    )
    def test_invalid_types_raise_type_error(
        self, kwargs: dict[str, object], expected_msg: str
    ) -> None:
        with pytest.raises(TypeError, match=expected_msg):
            InstrumentPack(**kwargs)  # type: ignore[arg-type]
