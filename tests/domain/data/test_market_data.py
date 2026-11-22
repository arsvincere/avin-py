# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import pytest
from avin.domain.data.market_data import MarketData


class TestMarketData:
    @pytest.mark.parametrize(
        ("member", "expected_str", "expected_key"),
        [
            (MarketData.BAR_1M, "Bar 1M", "bar_1m"),
            (MarketData.BAR_5M, "Bar 5M", "bar_5m"),
            (MarketData.BAR_10M, "Bar 10M", "bar_10m"),
            (MarketData.BAR_15M, "Bar 15M", "bar_15m"),
            (MarketData.BAR_1H, "Bar 1H", "bar_1h"),
            (MarketData.BAR_4H, "Bar 4H", "bar_4h"),
            (MarketData.BAR_DAY, "Bar D", "bar_day"),
            (MarketData.BAR_WEEK, "Bar W", "bar_week"),
            (MarketData.BAR_MONTH, "Bar M", "bar_month"),
            (MarketData.TICK, "Tick", "tick"),
            (MarketData.BOOK, "Book", "book"),
            (MarketData.TRADE_STATS, "Trade Stats", "trade_stats"),
            (MarketData.ORDER_STATS, "Order Stats", "order_stats"),
            (MarketData.OB_STATS, "OB Stats", "ob_stats"),
        ],
    )
    def test_str_and_key(
        self, member: MarketData, expected_str: str, expected_key: str
    ) -> None:
        assert str(member) == expected_str
        assert member.key() == expected_key

    def test_all_members_covered(self) -> None:
        assert len(MarketData) == 14

    @pytest.mark.parametrize("member", list(MarketData))
    def test_roundtrip_key(self, member: MarketData) -> None:
        assert MarketData.from_key(member.key()) is member

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("bar_1m", MarketData.BAR_1M),
            ("BAR_1H", MarketData.BAR_1H),
            ("  bar_day \n\t ", MarketData.BAR_DAY),
            ("tick", MarketData.TICK),
            ("TRADE_STATS", MarketData.TRADE_STATS),
            ("Ob_Stats", MarketData.OB_STATS),
        ],
    )
    def test_from_key_valid(self, raw: str, expected: MarketData) -> None:
        assert MarketData.from_key(raw) is expected

    @pytest.mark.parametrize(
        "invalid_key", ["", "   ", "bar_2m", "1m", "candles", "unknown"]
    )
    def test_from_key_unknown_raises_value_error(
        self, invalid_key: str
    ) -> None:
        with pytest.raises(
            ValueError, match=f"Unknown MarketData '{invalid_key}'"
        ):
            MarketData.from_key(invalid_key)

    def test_from_key_error_lists_available_members(self) -> None:
        expected_list = ", ".join(m.name for m in MarketData)
        with pytest.raises(ValueError, match=f"Available: {expected_list}"):
            MarketData.from_key("invalid")

    @pytest.mark.parametrize(
        "non_str", [None, 123, ["tick"], MarketData.TICK]
    )
    def test_from_key_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            MarketData.from_key(non_str)  # type: ignore[arg-type]
