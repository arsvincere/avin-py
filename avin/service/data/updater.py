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
from avin.domain.time import Time
from avin.domain.time_range import TimeRange
from avin.service.data.df import bars_to_df
from avin.service.data.result import DataUpdateResult
from avin.service.instrument.service import InstrumentService
from avin.service.provider import DataProvider
from avin.storage.market_data import MarketDataStorage
from avin.storage.market_data_key import MarketDataKey

log = logging.getLogger(__name__)


class DataUpdater:
    def __init__(
        self,
        storage: MarketDataStorage,
        instrument_service: InstrumentService,
    ) -> None:
        self._storage = storage
        self._instrument_service = instrument_service

    def update(self, prefix: MarketDataKey | None = None) -> DataUpdateResult:
        md_keys = _collect_md_keys(self._storage.keys(prefix))
        saved_packs: list[BarPack] = []

        for md_key in md_keys:
            assert md_key.iid is not None
            assert md_key.md is not None

            p = md_key.provider
            iid = md_key.iid
            md = md_key.md

            if md not in DataProvider.available_market_data(p):
                log.info(
                    f"Skipped update for {p} {iid} {md}: "
                    "not supported directly by provider"
                )
                continue

            i = self._instrument_service.get_instrument(p, iid)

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
        md_key = MarketDataKey(p, i.iid, md)
        last_t = self._storage.last_time(md_key)
        assert last_t is not None

        tf = md.to_tf()
        begin = tf.end_frame(last_t)
        end = tf.begin_frame(Time.now())

        if begin >= end:
            return []  # еще нет завершенного бара после прошлого апдейта

        saved_packs: list[BarPack] = []
        for y in TimeRange(begin, end).years():
            year_tr = y.time_range()
            b = max(year_tr.begin, begin)
            e = min(year_tr.end, end)
            if b >= e:
                continue  # стык года, begin/end попали на YYYY-01-01 00:00

            tr = TimeRange(b, e)
            pack = DataProvider.fetch_bars(i, tf, tr)
            if pack.is_empty:
                log.warning(f"No new data for {p} {i} {tf} {tr}")
                continue  # выходные на бирже или инструмент делистнули

            year_key = MarketDataKey(p, i.iid, md, y)
            df = bars_to_df(pack)
            if self._storage.is_exist(year_key):
                old_df = self._storage.load(year_key)
                df = pl.concat([old_df, df])

            self._storage.save(year_key, df)
            saved_packs.append(pack)

        return saved_packs

    def _update_ticks(
        self, i: InstrumentInfo, md: MarketData
    ) -> list[BarPack]:
        raise NotImplementedError("Ticks update is not implemented yet")


def _collect_md_keys(keys: list[MarketDataKey]) -> list[MarketDataKey]:
    md_keys: list[MarketDataKey] = []
    seen: set[MarketDataKey] = set()
    for key in keys:
        md_key = MarketDataKey(key.provider, key.iid, key.md)
        if md_key not in seen:
            seen.add(md_key)
            md_keys.append(md_key)

    return md_keys
