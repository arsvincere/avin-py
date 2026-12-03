# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging

import polars as pl

from avin.domain.data.bar_pack import BarPack
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.time.time import Time
from avin.domain.time.time_range import TimeRange
from avin.domain.time.year import Year
from avin.service.data.df import bars_to_df
from avin.service.data.result import DataUpdateResult
from avin.service.instruments.service import InstrumentsService
from avin.service.provider import DataProvider
from avin.storage.data import DataStorage
from avin.storage.data_key import DataKey

log = logging.getLogger(__name__)


class DataUpdater:
    def __init__(
        self,
        storage: DataStorage,
        instruments_service: InstrumentsService,
    ) -> None:
        self._storage = storage
        self._instruments = instruments_service

    def update(self, prefix: DataKey | None = None) -> DataUpdateResult:
        year_keys = self._storage.keys(prefix)
        md_keys = _collect_md_keys(year_keys)
        saved_packs: list[BarPack] = []

        for md_key in md_keys:
            p, iid, md = md_key.as_provider_iid_md()
            if md not in DataProvider.available_market_data(p):
                log.info(
                    f"Skipped update for {p} {iid} {md}: "
                    "not supported directly by provider"
                )
                continue

            i = self._instruments.get_instrument(p, iid)

            if md.is_bar:
                saved_packs.extend(self._update_bars(i, md))
            elif md.is_tick:
                saved_packs.extend(self._update_ticks(i, md))
            else:
                raise NotImplementedError(f"Update {md} is not implemented")

        return DataUpdateResult(tuple(saved_packs))

    def _update_bars(
        self, i: InstrumentInfo, md: MarketData
    ) -> list[BarPack]:
        p = i.provider
        iid = i.iid
        md_key = DataKey(p, i.iid, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        tf = md.to_tf()
        begin = tf.end_frame(last_t)
        end = tf.begin_frame(Time.now())

        if begin >= end:
            return []  # еще нет завершенного бара после прошлого апдейта

        saved_packs: list[BarPack] = []
        for tr in TimeRange(begin, end).split_by_years():
            pack = DataProvider.fetch_bars(i, tf, tr)
            if pack.is_empty:
                log.warning(f"No new data for {p} {i} {tf} {tr}")
                continue

            year_key = DataKey(p, iid, md, Year.from_time(tr.begin))
            df = bars_to_df(pack)
            if self._storage.is_exist(year_key):
                old_df = self._storage.load_file(year_key)
                df = pl.concat([old_df, df])

            self._storage.save_file(year_key, df)
            saved_packs.append(pack)

        return saved_packs

    def _update_ticks(
        self, i: InstrumentInfo, md: MarketData
    ) -> list[BarPack]:
        raise NotImplementedError("Ticks update is not implemented yet")


def _collect_md_keys(year_keys: list[DataKey]) -> list[DataKey]:
    unique_md_keys = dict.fromkeys(
        DataKey(k.provider, k.iid, k.md) for k in year_keys
    )

    return list(unique_md_keys)
