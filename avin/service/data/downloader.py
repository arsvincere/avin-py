# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.service.data.df import bars_to_df
from avin.service.data.result import DataDownloadResult
from avin.service.instruments.service import InstrumentsService
from avin.service.provider import DataProvider
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataDownloader:
    def __init__(
        self,
        storage: DataStorage,
        instruments_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instruments = instruments_service

    def download(
        self,
        provider: Provider,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        i = self._instruments.get_instrument(provider, iid)
        full_range = DataProvider.available_range(i, md)

        if full_range is None:
            return DataDownloadResult(i, md, ())

        if year is not None:
            sub_range = full_range.intersect(TimeRange.from_year(year))
            ranges = [sub_range] if sub_range is not None else []
        else:
            ranges = full_range.split_by_years()

        if md.is_bar:
            return self._download_bars(i, md, ranges)

        if md.is_tick:
            return self._download_ticks(i, md, ranges)

        raise NotImplementedError(f"Download for {md} is not implemented")

    def _download_bars(
        self,
        i: InstrumentInfo,
        md: MarketData,
        ranges: list[TimeRange],
    ) -> DataDownloadResult:
        p = i.provider
        iid = i.iid
        tf = md.to_tf()
        saved_packs: list[BarPack] = []

        for tr in ranges:
            pack = DataProvider.fetch_bars(i, tf, tr)
            if pack.is_empty:
                log.warning(f"No data for {p} {i} {tf} {tr}")
                continue

            y = Year.from_time(tr.begin)
            key = DataKey(p, iid, md, y)
            self._storage.save_file(key, bars_to_df(pack))

            saved_packs.append(pack)

        return DataDownloadResult(i, md, tuple(saved_packs))

    def _download_ticks(
        self,
        i: InstrumentInfo,
        md: MarketData,
        ranges: list[TimeRange],
    ) -> DataDownloadResult:
        raise NotImplementedError("Ticks download is not implemented yet")
