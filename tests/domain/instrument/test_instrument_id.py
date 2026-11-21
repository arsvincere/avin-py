# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker


class TestInstrumentId:
    def test_creation_and_str(self) -> None:
        iid = InstrumentId(
            exchange=Exchange.MOEX,
            category=Category.SHARE,
            ticker=Ticker("SBER"),
        )
        assert iid.exchange is Exchange.MOEX
        assert iid.category is Category.SHARE
        assert iid.ticker == Ticker("SBER")
        assert str(iid) == "MOEX.SHARE.SBER"

    @pytest.mark.parametrize(
        ("exchange", "category", "ticker", "expected_str"),
        [
            (
                Exchange.MOEX,
                Category.SHARE,
                Ticker("SBER"),
                "MOEX.SHARE.SBER",
            ),
            (
                Exchange.MOEX,
                Category.FUTURE,
                Ticker("Si-12.26"),
                "MOEX.FUTURE.SI-12.26",
            ),
            (
                Exchange.BYBIT,
                Category.CRYPTO,
                Ticker("BTCUSDT"),
                "BYBIT.CRYPTO.BTCUSDT",
            ),
            (
                Exchange.BYBIT,
                Category.PERPETUAL,
                Ticker("ETHUSDT"),
                "BYBIT.PERPETUAL.ETHUSDT",
            ),
            (
                Exchange.BYBIT,
                Category.OPTION,
                Ticker("BTC-27MAR26-100000-C"),
                "BYBIT.OPTION.BTC-27MAR26-100000-C",
            ),
        ],
    )
    def test_roundtrip_str_and_parse(
        self,
        exchange: Exchange,
        category: Category,
        ticker: Ticker,
        expected_str: str,
    ) -> None:
        original = InstrumentId(exchange, category, ticker)
        as_str = str(original)

        assert as_str == expected_str
        assert InstrumentId.parse(as_str) == original

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (
                "MOEX.SHARE.SBER",
                InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
            ),
            (
                "moex.share.sber",
                InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER")),
            ),
            (
                "  Bybit.Perpetual.btcusdt \n",
                InstrumentId(
                    Exchange.BYBIT, Category.PERPETUAL, Ticker("BTCUSDT")
                ),
            ),
            (
                "MOEX.FUTURE.Si-12.26",
                InstrumentId(
                    Exchange.MOEX, Category.FUTURE, Ticker("SI-12.26")
                ),
            ),
        ],
    )
    def test_parse_valid_formats(
        self, raw: str, expected: InstrumentId
    ) -> None:
        assert InstrumentId.parse(raw) == expected

    def test_equality_hashing_and_immutability(self) -> None:
        iid1 = InstrumentId(Exchange.MOEX, Category.SHARE, Ticker("SBER"))
        iid2 = InstrumentId.parse("moex.share.sber")
        iid3 = InstrumentId(
            Exchange.BYBIT, Category.CRYPTO, Ticker("BTCUSDT")
        )

        assert iid1 == iid2
        assert iid1 != iid3
        assert hash(iid1) == hash(iid2)
        assert len({iid1, iid2, iid3}) == 2

        with pytest.raises(FrozenInstanceError):
            iid1.ticker = Ticker("GAZP")  # type: ignore[misc]

    @pytest.mark.parametrize(
        ("exchange", "category", "ticker", "expected_msg"),
        [
            (
                "MOEX",
                Category.SHARE,
                Ticker("SBER"),
                "Expected Exchange, got str",
            ),
            (
                Exchange.MOEX,
                "SHARE",
                Ticker("SBER"),
                "Expected Category, got str",
            ),
            (
                Exchange.MOEX,
                Category.SHARE,
                "SBER",
                "Expected Ticker, got str",
            ),
            (
                None,
                Category.SHARE,
                Ticker("SBER"),
                "Expected Exchange, got NoneType",
            ),
        ],
    )
    def test_init_invalid_field_types_raise_type_error(
        self,
        exchange: object,
        category: object,
        ticker: object,
        expected_msg: str,
    ) -> None:
        with pytest.raises(TypeError, match=expected_msg):
            InstrumentId(exchange, category, ticker)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        "invalid_str",
        [
            "",
            "   ",
            "MOEX",
            "MOEX.SHARE",
            "MOEX/SHARE/SBER",
            "MOEX-SHARE-SBER",
        ],
    )
    def test_parse_invalid_structure_raises_value_error(
        self, invalid_str: str
    ) -> None:
        with pytest.raises(ValueError, match="Invalid InstrumentId"):
            InstrumentId.parse(invalid_str)

    @pytest.mark.parametrize(
        "invalid_component_str",
        [
            "UNKNOWN.SHARE.SBER",  # неизвестная биржа
            "MOEX.UNKNOWN.SBER",  # неизвестная категория
            "MOEX.SHARE.",  # пустой тикер после второй точки
            "MOEX.SHARE.SBER GAZP",  # невалидные символы в тикере
        ],
    )
    def test_parse_invalid_components_raise_value_error(
        self, invalid_component_str: str
    ) -> None:
        with pytest.raises(ValueError):
            InstrumentId.parse(invalid_component_str)

    @pytest.mark.parametrize(
        "non_str",
        [None, 123, ["MOEX", "SHARE", "SBER"], ("MOEX", "SHARE", "SBER")],
    )
    def test_parse_non_str_raises_type_error(self, non_str: object) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            InstrumentId.parse(non_str)  # type: ignore[arg-type]
