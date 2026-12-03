# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass

from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.year import Year
from avin.storage.data_key import DataKey


@dataclass(frozen=True, slots=True)
class DownloadTask:
    instrument: InstrumentInfo
    md: MarketData
    year: Year

    @property
    def key(self) -> DataKey:
        return DataKey(
            self.instrument.provider, self.instrument.iid, self.md, self.year
        )


@dataclass(frozen=True, slots=True)
class UpdateTask:
    instrument: InstrumentInfo
    md: MarketData

    @property
    def md_key(self) -> DataKey:
        return DataKey(self.instrument.provider, self.instrument.iid, self.md)


@dataclass(frozen=True, slots=True)
class ConvertTask:
    instrument: InstrumentInfo
    source_md: MarketData
    target_md: MarketData
    year: Year

    @property
    def source_key(self) -> DataKey:
        return DataKey(
            self.instrument.provider,
            self.instrument.iid,
            self.source_md,
            self.year,
        )

    @property
    def target_key(self) -> DataKey:
        return DataKey(
            self.instrument.provider,
            self.instrument.iid,
            self.target_md,
            self.year,
        )
