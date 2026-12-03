# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from avin.domain.chart.bar import Bar
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.instrument.ticker import Ticker
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.domain.time.time import Time
from avin.domain.time.timeframe import TimeFrame

_NANOS_PER_MS = 1_000_000

_BYBIT_CATEGORY: dict[Category, str] = {
    Category.SPOT: "spot",
    Category.PERPETUAL: "linear",
}

_BYBIT_TF: dict[TimeFrame, str] = {
    TimeFrame.M1: "1",
    TimeFrame.M5: "5",
    TimeFrame.M15: "15",
    TimeFrame.H1: "60",
    TimeFrame.H4: "240",
    TimeFrame.DAY: "D",
    TimeFrame.WEEK: "W",
    TimeFrame.MONTH: "M",
}


def to_bybit_category(category: Category) -> str:
    bybit_cat = _BYBIT_CATEGORY.get(category)
    if bybit_cat is None:
        raise ValueError(f"Unsupported Bybit category: {category}")

    return bybit_cat


def to_bybit_tf(tf: TimeFrame) -> str:
    interval = _BYBIT_TF.get(tf)
    if interval is None:
        raise ValueError(f"Unsupported Bybit timeframe: {tf}")

    return interval


def to_bybit_time(time: Time) -> int:
    return time.ts // _NANOS_PER_MS


def from_bybit_time(ms: int | str) -> Time:
    return Time(int(ms) * _NANOS_PER_MS)


def from_bybit_bar(item: list[str]) -> Bar:
    # item = [ts_millisecond, o, h, l, c, vol, val]
    return Bar(
        t=from_bybit_time(item[0]),
        o=float(item[1]),
        h=float(item[2]),
        l=float(item[3]),
        c=float(item[4]),
        v=float(item[5]),
    )


def from_bybit_spot(spots: list[dict]) -> list[InstrumentInfo]:
    result = []

    for item in spots:
        ticker = Ticker(item["symbol"])
        name = item["symbol"]
        currency = item["quoteCoin"]
        price_step = Price(float(item["priceFilter"]["tickSize"]))
        quantity_step = Quantity(
            float(item["lotSizeFilter"]["basePrecision"])
        )

        info = InstrumentInfo(
            provider=Provider.BYBIT,
            iid=InstrumentId(Exchange.BYBIT, Category.SPOT, ticker),
            name=name,
            currency=currency,
            price_step=price_step,
            quantity_step=quantity_step,
            raw_info=item,
        )

        result.append(info)

    return result


def from_bybit_perpetual(perpetuals: list[dict]) -> list[InstrumentInfo]:
    result = []

    for item in perpetuals:
        ticker = Ticker(item["symbol"])
        name = item["symbol"]
        currency = item["quoteCoin"]
        price_step = Price(float(item["priceFilter"]["tickSize"]))
        quantity_step = Quantity(float(item["lotSizeFilter"]["qtyStep"]))

        info = InstrumentInfo(
            provider=Provider.BYBIT,
            iid=InstrumentId(Exchange.BYBIT, Category.PERPETUAL, ticker),
            name=name,
            currency=currency,
            price_step=price_step,
            quantity_step=quantity_step,
            raw_info=item,
        )

        result.append(info)

    return result
