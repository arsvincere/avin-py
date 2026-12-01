# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import msgspec
import polars as pl

from avin.domain.data.data_kind import DataKind
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.storage.analytics_key import AnalyticsKey
from avin.storage.analytics_storage import AnalyticsStorage, DataType

type SaveInput = DataType | msgspec.Struct


class AnalyticsService:
    def __init__(self, storage: AnalyticsStorage) -> None:
        self._storage = storage

    def is_exist(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        kind: DataKind,
    ) -> bool:
        key = AnalyticsKey(i.provider, i.iid, md, name, kind)

        return self._storage.is_exist(key)

    def save(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        data: SaveInput,
        kind: DataKind,
    ) -> None:
        kind, payload = _resolve_payload(data)
        key = AnalyticsKey(i.provider, i.iid, md, name, kind)
        self._storage.save(key, payload)

    def load(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        kind: DataKind,
        columns: Sequence[str] | None = None,
    ) -> DataType:
        key = AnalyticsKey(i.provider, i.iid, md, name, kind)

        return self._storage.load(key, columns=columns)

    def delete(
        self,
        i: InstrumentInfo,
        md: MarketData,
        name: str,
        kind: DataKind,
    ) -> None:
        key = AnalyticsKey(i.provider, i.iid, md, name, kind)
        self._storage.delete(key)


def _resolve_payload(data: SaveInput) -> tuple[DataKind, DataType]:
    if isinstance(data, pl.DataFrame):
        return DataKind.DF, data

    if isinstance(data, msgspec.Struct):
        builtins: dict[str, Any] = msgspec.to_builtins(data)
        return DataKind.JSON, builtins

    if isinstance(data, dict | list):
        return DataKind.JSON, data

    if isinstance(data, str):
        return DataKind.TEXT, data

    if isinstance(data, bytes):
        return DataKind.BIN, data

    raise TypeError(f"Unsupported analytics data type: {type(data).__name__}")
