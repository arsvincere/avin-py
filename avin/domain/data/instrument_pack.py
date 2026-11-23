# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable, Iterator

from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_info import InstrumentInfo


class InstrumentPack:
    def __init__(
        self,
        provider: DataProvider,
        exchange: Exchange,
        category: Category,
        instruments: Iterable[InstrumentInfo],
    ) -> None:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        if not isinstance(exchange, Exchange):
            raise TypeError(
                f"Expected Exchange, got {type(exchange).__name__}"
            )

        if not isinstance(category, Category):
            raise TypeError(
                f"Expected Category, got {type(category).__name__}"
            )

        items = list(instruments)
        if not items:
            raise ValueError(
                f"InstrumentPack [{provider} {exchange} {category}] "
                "cannot be empty"
            )

        self._provider = provider
        self._exchange = exchange
        self._category = category
        self._instruments: list[InstrumentInfo] = []

        for instrument in items:
            self.add(instrument)

    def __len__(self) -> int:
        return len(self._instruments)

    def __iter__(self) -> Iterator[InstrumentInfo]:
        return iter(self._instruments)

    def __str__(self) -> str:
        p = self._provider.key()
        e = self._exchange.key()
        c = self._category.key()
        n = len(self)
        return f"InstrumentPack[{p}-{e}-{c}, len={n}]"

    @property
    def provider(self) -> DataProvider:
        return self._provider

    @property
    def exchange(self) -> Exchange:
        return self._exchange

    @property
    def category(self) -> Category:
        return self._category

    @property
    def instruments(self) -> list[InstrumentInfo]:
        return list(self._instruments)

    def add(self, instrument: InstrumentInfo) -> None:
        if not isinstance(instrument, InstrumentInfo):
            raise TypeError(
                f"Expected InstrumentInfo, got {type(instrument).__name__}"
            )

        if self._provider is not instrument.provider:
            raise ValueError(
                f"Instrument provider mismatch: expected {self._provider}, "
                f"got {instrument.provider}"
            )

        if self._exchange is not instrument.exchange:
            raise ValueError(
                f"Instrument exchange mismatch: expected {self._exchange}, "
                f"got {instrument.exchange}"
            )

        if self._category is not instrument.category:
            raise ValueError(
                f"Instrument category mismatch: expected {self._category}, "
                f"got {instrument.category}"
            )

        self._instruments.append(instrument)
