# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterable

from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.service.instruments.result import (
    InstrumentCacheResult,
    InstrumentDeleteResult,
    InstrumentInfoResult,
    InstrumentPruneResult,
)
from avin.service.provider import DataProvider
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey

_cache: dict[InstrumentsKey, dict[InstrumentId, InstrumentInfo]] = {}


class InstrumentsService:
    def __init__(self, storage: InstrumentsStorage) -> None:
        if not isinstance(storage, InstrumentsStorage):
            raise TypeError(
                f"Expected InstrumentsStorage, got {type(storage).__name__}"
            )

        self._storage = storage

    def get_instrument(
        self, provider: Provider, iid: InstrumentId
    ) -> InstrumentInfo:
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )

        key = InstrumentsKey(provider, iid.exchange, iid.category)
        bucket = _get_bucket(self._storage, key)
        instrument = bucket.get(iid)
        if instrument is None:
            raise LookupError(f"Instrument '{iid}' not found for {provider}")

        return instrument

    def get_list(
        self,
        provider: Provider,
        exchange: Exchange | None = None,
        category: Category | None = None,
    ) -> list[InstrumentInfo]:
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if exchange is not None and not isinstance(exchange, Exchange):
            raise TypeError(
                f"Expected Exchange, got {type(exchange).__name__}"
            )
        if category is not None and not isinstance(category, Category):
            raise TypeError(
                f"Expected Category, got {type(category).__name__}"
            )

        prefix = InstrumentsKey(provider, exchange, category)
        keys = [prefix] if prefix.is_file else self._storage.keys(prefix)

        result: list[InstrumentInfo] = []
        for key in keys:
            bucket = _get_bucket(self._storage, key)
            result.extend(bucket.values())

        if not result:
            raise FileNotFoundError(
                f"No cached instruments found for '{prefix}'"
            )

        return result

    def search(
        self,
        query: str = "",
        provider: Provider | None = None,
        exchange: Exchange | None = None,
        category: Category | None = None,
    ) -> list[InstrumentInfo]:
        if not isinstance(query, str):
            raise TypeError(f"Expected str, got {type(query).__name__}")
        if provider is not None and not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if exchange is not None and not isinstance(exchange, Exchange):
            raise TypeError(
                f"Expected Exchange, got {type(exchange).__name__}"
            )
        if category is not None and not isinstance(category, Category):
            raise TypeError(
                f"Expected Category, got {type(category).__name__}"
            )

        keys = [
            key
            for key in self._storage.keys()
            if (provider is None or key.provider is provider)
            and (exchange is None or key.exchange is exchange)
            and (category is None or key.category is category)
        ]

        query = query.strip().lower()
        if not query:
            result: list[InstrumentInfo] = []
            for key in keys:
                bucket = _get_bucket(self._storage, key)
                result.extend(bucket.values())
            return result

        by_id: list[InstrumentInfo] = []
        by_name: list[InstrumentInfo] = []
        for key in keys:
            instruments = _get_bucket(self._storage, key).values()
            for i in instruments:
                if query in str(i.iid).lower():
                    by_id.append(i)
                elif query in i.name.lower():
                    by_name.append(i)

        return [*by_id, *by_name]

    def cache(self, provider: Provider) -> InstrumentCacheResult:
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        packs = DataProvider.fetch_instruments(provider)
        _evict_provider(provider)

        for pack in packs:
            key = InstrumentsKey(pack.provider, pack.exchange, pack.category)
            self._storage.save(key, pack)
            _cache[key] = {info.iid: info for info in pack}

        return InstrumentCacheResult(provider, tuple(packs))

    def info(self) -> InstrumentInfoResult:
        items = tuple(
            (key, len(self._storage.load(key)), self._storage.size(key))
            for key in self._storage.keys()
        )

        return InstrumentInfoResult(items)

    def prune(
        self, allowed_providers: Iterable[Provider]
    ) -> InstrumentPruneResult:
        allowed: set[Provider] = set()
        for provider in allowed_providers:
            if not isinstance(provider, Provider):
                raise TypeError(
                    f"Expected DataProvider, got {type(provider).__name__}"
                )
            allowed.add(provider)

        cached = {key.provider for key in self._storage.keys()}
        remove = [p for p in Provider if p in cached and p not in allowed]

        for provider in remove:
            self._storage.delete(InstrumentsKey(provider))
            _evict_provider(provider)

        return InstrumentPruneResult(tuple(remove))

    def delete(self, provider: Provider) -> InstrumentDeleteResult:
        if not isinstance(provider, Provider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        key = InstrumentsKey(provider)
        existed = self._storage.is_exist(key)
        if existed:
            self._storage.delete(key)
        _evict_provider(provider)

        return InstrumentDeleteResult(provider, existed)


def _get_bucket(
    storage: InstrumentsStorage, key: InstrumentsKey
) -> dict[InstrumentId, InstrumentInfo]:
    bucket = _cache.get(key)
    if bucket is None:
        instruments = storage.load(key)
        bucket = {info.iid: info for info in instruments}
        _cache[key] = bucket

    return bucket


def _evict_provider(provider: Provider) -> None:
    stale = [key for key in _cache if key.provider is provider]
    for key in stale:
        del _cache[key]
