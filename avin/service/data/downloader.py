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
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.domain.year import Year
from avin.service.data.df import bars_to_df
from avin.service.data.result import DataDownloadResult
from avin.service.instrument.service import InstrumentService
from avin.service.provider import DataProvider
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey

log = logging.getLogger(__name__)


class DataDownloader:
    def __init__(
        self,
        storage: MarketDataStorage,
        instrument_service: InstrumentService,
    ) -> None:
        self._storage = storage
        self._instrument_service = instrument_service

    def download(
        self,
        provider: Provider,
        iid: InstrumentId,
        md: MarketData,
        year: Year | None = None,
    ) -> DataDownloadResult:
        i = self._instrument_service.get_instrument(provider, iid)

        if md.is_bar:
            return self._download_bars(i, md, year)
        if md.is_tick:
            return self._download_ticks(i, md, year)

        raise NotImplementedError(f"Download for {md} is not implemented")

    def _download_bars(
        self,
        i: InstrumentInfo,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        p = i.provider
        tf = md.to_tf()
        begin = DataProvider.first_available_time(i, md)
        end = tf.begin_frame(Time.now())

        # инструмент только что залистился, и еще нет завершенного бара:
        if begin >= end:
            return DataDownloadResult(i, md, ())

        years = [year] if year is not None else TimeRange(begin, end).years()
        saved_packs: list[BarPack] = []
        for y in years:
            year_tr = y.time_range()
            b = max(year_tr.begin, begin)
            e = min(year_tr.end, end)
            if b >= e:
                continue  # возможно при year not in [begin, end)

            tr = TimeRange(b, e)
            pack = DataProvider.fetch_bars(i, tf, tr)
            if pack.is_empty:
                log.warning(f"No data for {p} {i} {tf} {tr}")
                continue  # возможно если делистнули

            key = MarketDataKey(p, i.iid, md, y)
            df = bars_to_df(pack)
            self._storage.save(key, df)

            saved_packs.append(pack)

        return DataDownloadResult(i, md, tuple(saved_packs))

    def _download_ticks(
        self,
        i: InstrumentInfo,
        md: MarketData,
        year: Year | None,
    ) -> DataDownloadResult:
        raise NotImplementedError("Ticks download is not implemented yet")
