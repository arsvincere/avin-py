# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from typing import Any

from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.ticker import Ticker
from avin.domain.price import Price
from avin.domain.quantity import Quantity


@dataclass(frozen=True, slots=True)
class InstrumentInfo:
    provider: DataProvider
    iid: InstrumentId
    name: str
    currency: str
    price_step: Price
    quantity_step: Quantity
    raw_info: dict[str, Any] = field(compare=False)

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        if not isinstance(self.iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(self.iid).__name__}"
            )

        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("InstrumentInfo name cannot be empty")

        if not isinstance(self.currency, str) or not self.currency.strip():
            raise ValueError("InstrumentInfo currency cannot be empty")

        if not isinstance(self.price_step, Price):
            raise TypeError(
                f"Expected Price, got {type(self.price_step).__name__}"
            )
        if self.price_step.value <= 0:
            raise ValueError(
                f"'price_step' must be > 0, got {self.price_step!r}"
            )

        if not isinstance(self.quantity_step, Quantity):
            raise TypeError(
                f"Expected Quantity, got {type(self.quantity_step).__name__}"
            )
        if self.quantity_step.value <= 0:
            raise ValueError(
                f"'quantity_step' must be > 0, got {self.quantity_step!r}"
            )

        if not isinstance(self.raw_info, dict):
            raise TypeError(
                f"Expected dict for 'raw_info', "
                f"got {type(self.raw_info).__name__}"
            )

    def __str__(self) -> str:
        return str(self.iid)

    @property
    def exchange(self) -> Exchange:
        return self.iid.exchange

    @property
    def category(self) -> Category:
        return self.iid.category

    @property
    def ticker(self) -> Ticker:
        return self.iid.ticker

    def round_price(self, price: Price) -> Price:
        if not isinstance(price, Price):
            raise TypeError(f"Expected Price, got {type(price).__name__}")

        p = Decimal(str(price.value))
        step = Decimal(str(self.price_step.value))
        steps = (p / step).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

        return Price(float(steps * step))

    def round_quantity(self, quantity: Quantity) -> Quantity:
        if not isinstance(quantity, Quantity):
            raise TypeError(
                f"Expected Quantity, got {type(quantity).__name__}"
            )

        q = Decimal(str(quantity.value))
        step = Decimal(str(self.quantity_step.value))
        steps = (q / step).quantize(Decimal("1"), rounding=ROUND_DOWN)

        return Quantity(float(steps * step))

    def to_dict(self) -> dict[str, Any]:
        return {
            "provider": self.provider.key(),
            "iid": str(self.iid),
            "name": self.name,
            "currency": self.currency,
            "price_step": self.price_step.value,
            "quantity_step": self.quantity_step.value,
            "raw_info": self.raw_info,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> InstrumentInfo:
        return cls(
            provider=DataProvider.from_key(data["provider"]),
            iid=InstrumentId.parse(data["iid"]),
            name=data["name"],
            currency=data["currency"],
            price_step=Price(data["price_step"]),
            quantity_step=Quantity(data["quantity_step"]),
            raw_info=data["raw_info"],
        )
