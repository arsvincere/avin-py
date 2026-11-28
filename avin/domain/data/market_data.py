# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum

from avin.domain.timeframe import TimeFrame


class MarketData(enum.Enum):
    BAR_1M = "Bar 1M"
    BAR_5M = "Bar 5M"
    BAR_10M = "Bar 10M"
    BAR_15M = "Bar 15M"
    BAR_1H = "Bar 1H"
    BAR_4H = "Bar 4H"
    BAR_DAY = "Bar D"
    BAR_WEEK = "Bar W"
    BAR_MONTH = "Bar M"

    TICK = "Tick"
    BOOK = "Book"
    TRADE_STATS = "Trade Stats"
    ORDER_STATS = "Order Stats"
    OB_STATS = "OB Stats"

    def __str__(self) -> str:
        return self.value

    @property
    def is_bar(self) -> bool:
        return self in _MD_TF

    @property
    def is_tick(self) -> bool:
        return self is MarketData.TICK

    def key(self) -> str:
        return self.name.lower()

    def to_tf(self) -> TimeFrame:
        tf = _MD_TF.get(self)
        if tf is None:
            raise ValueError(f"{self} is not a bar market data type")

        return tf

    def can_convert_to(self, target: MarketData) -> bool:
        if not isinstance(target, MarketData):
            raise TypeError(
                f"Expected MarketData, got {type(target).__name__}"
            )

        if self is target:
            return False

        if self.is_bar and target.is_bar:
            if self is MarketData.BAR_MONTH:
                return False
            if target is MarketData.BAR_MONTH:
                return self.to_tf() <= TimeFrame.DAY
            return target.to_tf().seconds % self.to_tf().seconds == 0

        return False

    @classmethod
    def can_convert(cls, source: MarketData, target: MarketData) -> bool:
        if source is target:
            return False

        if source.is_bar and target.is_bar:
            if source is MarketData.BAR_MONTH:
                return False
            if target is MarketData.BAR_MONTH:
                return source.to_tf() <= TimeFrame.DAY
            return target.to_tf().seconds % source.to_tf().seconds == 0

        return False

    @classmethod
    def from_tf(cls, tf: TimeFrame) -> MarketData:
        if not isinstance(tf, TimeFrame):
            raise TypeError(f"Expected TimeFrame, got {type(tf).__name__}")

        md = _TF_MD.get(tf)
        if md is None:
            raise ValueError(f"Unknown TimeFrame: {tf}")

        return md

    @classmethod
    def from_key(cls, key: str) -> MarketData:
        if not isinstance(key, str):
            raise TypeError(f"Expected str, got {type(key).__name__}")

        normalized = key.strip().lower()

        for member in cls:
            if member.key() == normalized:
                return member

        raise ValueError(
            f"Unknown MarketData '{key}'. "
            f"Available: {', '.join(cls._member_names_)}"
        )


_MD_TF: dict[MarketData, TimeFrame] = {
    MarketData.BAR_1M: TimeFrame.M1,
    MarketData.BAR_5M: TimeFrame.M5,
    MarketData.BAR_10M: TimeFrame.M10,
    MarketData.BAR_15M: TimeFrame.M15,
    MarketData.BAR_1H: TimeFrame.H1,
    MarketData.BAR_4H: TimeFrame.H4,
    MarketData.BAR_DAY: TimeFrame.DAY,
    MarketData.BAR_WEEK: TimeFrame.WEEK,
    MarketData.BAR_MONTH: TimeFrame.MONTH,
}

_TF_MD: dict[TimeFrame, MarketData] = {tf: md for md, tf in _MD_TF.items()}
