# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId


@dataclass(frozen=True, slots=True)
class AnalyticsKey:
    provider: Provider
    iid: InstrumentId
    md: MarketData
    name: str
    kind: DataKind

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Analytics name cannot be empty")

        parts = self.name.split(".")
        if any(not p or "/" in p or "\\" in p for p in parts):
            raise ValueError(
                f"Invalid analytics name '{self.name}': "
                "must be dot-separated without empty parts or slashes"
            )

    def __str__(self) -> str:
        return str(self.path())

    def path(self) -> Path:
        parts = self.name.split(".")
        rel = (
            Path(self.provider.key())
            / self.iid.exchange.key()
            / self.iid.category.key()
            / self.iid.ticker.key()
            / self.md.key()
            / Path(*parts)
        )

        return rel.with_suffix(f".{self.kind}")
