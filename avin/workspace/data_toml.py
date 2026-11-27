# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.time import Time
from avin.domain.timeframe import TimeFrame
from avin.domain.year import Year


@dataclass(frozen=True, slots=True)
class DataProviderSet:
    provider: DataProvider
    instruments: list[InstrumentId]

    bar_history_years: int
    bar_timeframes: list[TimeFrame]

    tick_history_years: int

    time_footprints: list[TimeFrame]
    tick_footprints: list[int]
    volume_footprints: list[int]
    value_footprints: list[int]

    def __post_init__(self) -> None:
        if not isinstance(self.provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(self.provider).__name__}"
            )

        _check_list(self.instruments, InstrumentId, "instruments")
        _check_list(self.bar_timeframes, TimeFrame, "bar_timeframes")
        _check_list(self.time_footprints, TimeFrame, "time_footprints")

        _check_non_negative_int(self.bar_history_years, "bar_history_years")
        _check_non_negative_int(self.tick_history_years, "tick_history_years")

        _check_positive_int_list(self.tick_footprints, "tick_footprints")
        _check_positive_int_list(self.volume_footprints, "volume_footprints")
        _check_positive_int_list(self.value_footprints, "value_footprints")


class DataToml:
    def __init__(self, path: Path) -> None:
        if not isinstance(path, Path):
            raise TypeError(f"Expected Path, got {type(path).__name__}")

        if not path.is_file():
            raise FileNotFoundError(f"Data manifest file not found: {path}")

        self._path = path.resolve()

        with self._path.open("rb") as f:
            data = tomllib.load(f)

        self._sets = self._parse_sets(data)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def sets(self) -> list[DataProviderSet]:
        return list(self._sets)

    @property
    def providers(self) -> list[DataProvider]:
        return [s.provider for s in self._sets]

    def get_set(self, provider: DataProvider) -> DataProviderSet | None:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )

        for s in self._sets:
            if s.provider is provider:
                return s

        return None

    def is_allowed(
        self,
        provider: DataProvider,
        iid: InstrumentId,
        md: MarketData,
        year: Year,
    ) -> bool:
        if not isinstance(provider, DataProvider):
            raise TypeError(
                f"Expected DataProvider, got {type(provider).__name__}"
            )
        if not isinstance(iid, InstrumentId):
            raise TypeError(
                f"Expected InstrumentId, got {type(iid).__name__}"
            )
        if not isinstance(md, MarketData):
            raise TypeError(f"Expected MarketData, got {type(md).__name__}")
        if not isinstance(year, Year):
            raise TypeError(f"Expected Year, got {type(year).__name__}")

        pset = self.get_set(provider)
        if pset is None or iid not in pset.instruments:
            return False

        current_year = Year.from_time(Time.now()).value
        if md.is_bar:
            if (
                md.to_tf() not in pset.bar_timeframes
                or pset.bar_history_years <= 0
            ):
                return False
            min_year = current_year - pset.bar_history_years + 1
            return year.value >= min_year

        if md is MarketData.TICK:
            if pset.tick_history_years <= 0:
                return False
            min_year = current_year - pset.tick_history_years + 1
            return year.value >= min_year

        return False

    def _parse_sets(self, data: dict[str, object]) -> list[DataProviderSet]:
        result: list[DataProviderSet] = []

        for key, section in data.items():
            if not isinstance(section, dict):
                raise ValueError(
                    f"Section [{key}] in data.toml must be a table"
                )

            result.append(self._parse_provider_set(key, section))

        return result

    def _parse_provider_set(
        self,
        key: str,
        section: dict[str, object],
    ) -> DataProviderSet:
        provider = DataProvider.from_key(key)
        instruments = _parse_instruments(key, section)
        bar_history_years = _parse_bar_history_years(key, section)
        bar_timeframes = _parse_bar_timeframes(key, section)
        tick_history_years = _parse_tick_history_years(key, section)
        time_footprints = _parse_time_footprints(key, section)
        tick_footprints = _parse_tick_footprints(key, section)
        volume_footprints = _parse_volume_footprints(key, section)
        value_footprints = _parse_value_footprints(key, section)

        return DataProviderSet(
            provider=provider,
            instruments=instruments,
            bar_history_years=bar_history_years,
            bar_timeframes=bar_timeframes,
            tick_history_years=tick_history_years,
            time_footprints=time_footprints,
            tick_footprints=tick_footprints,
            volume_footprints=volume_footprints,
            value_footprints=value_footprints,
        )


# DataProviderSet helpers ----------------------------------------------------


def _check_list(items: object, item_type: type, name: str) -> None:
    if not isinstance(items, list):
        raise TypeError(
            f"Expected list for '{name}', got {type(items).__name__}"
        )

    for item in items:
        if not isinstance(item, item_type):
            raise TypeError(
                f"Expected {item_type.__name__} in '{name}', "
                f"got {type(item).__name__}"
            )


def _check_non_negative_int(value: object, name: str) -> None:
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(
            f"Expected int for '{name}', got {type(value).__name__}"
        )

    if value < 0:
        raise ValueError(f"'{name}' cannot be negative, got {value}")


def _check_positive_int_list(items: object, name: str) -> None:
    if not isinstance(items, list):
        raise TypeError(
            f"Expected list for '{name}', got {type(items).__name__}"
        )

    for item in items:
        if not isinstance(item, int) or isinstance(item, bool):
            raise TypeError(
                f"Expected int in '{name}', got {type(item).__name__}"
            )
        if item <= 0:
            raise ValueError(f"Values in '{name}' must be > 0, got {item}")


# DataToml helpers -----------------------------------------------------------


def _parse_instruments(
    key: str, section: dict[str, object]
) -> list[InstrumentId]:
    raw = section.get("instruments")
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError(
            f"Missing or invalid '{key}.instruments' in data.toml: "
            "expected list of strings"
        )

    return [InstrumentId.parse(item) for item in raw]


def _parse_bar_history_years(key: str, section: dict[str, object]) -> int:
    bars = section.get("bars")
    if bars is None:
        return 0

    if not isinstance(bars, dict):
        raise ValueError(f"Section [{key}.bars] in data.toml must be a table")

    raw = bars.get("history_years", 0)
    if not isinstance(raw, int) or isinstance(raw, bool):
        raise ValueError(
            f"Invalid '{key}.bars.history_years' in data.toml: expected int"
        )
    if raw < 0:
        raise ValueError(
            f"'{key}.bars.history_years' cannot be negative, got {raw}"
        )

    return raw


def _parse_bar_timeframes(
    key: str, section: dict[str, object]
) -> list[TimeFrame]:
    bars = section.get("bars")
    if bars is None:
        return []

    if not isinstance(bars, dict):
        raise ValueError(f"Section [{key}.bars] in data.toml must be a table")

    raw = bars.get("timeframes", [])
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError(
            f"Invalid '{key}.bars.timeframes' in data.toml: "
            "expected list of strings"
        )

    return [TimeFrame.from_key(item) for item in raw]


def _parse_tick_history_years(key: str, section: dict[str, object]) -> int:
    ticks = section.get("ticks")
    if ticks is None:
        return 0

    if not isinstance(ticks, dict):
        raise ValueError(
            f"Section [{key}.ticks] in data.toml must be a table"
        )

    raw = ticks.get("history_years", 0)
    if not isinstance(raw, int) or isinstance(raw, bool):
        raise ValueError(
            f"Invalid '{key}.ticks.history_years' in data.toml: expected int"
        )
    if raw < 0:
        raise ValueError(
            f"'{key}.ticks.history_years' cannot be negative, got {raw}"
        )

    return raw


def _parse_time_footprints(
    key: str, section: dict[str, object]
) -> list[TimeFrame]:
    footprints = section.get("footprints")
    if footprints is None:
        return []

    if not isinstance(footprints, dict):
        raise ValueError(
            f"Section [{key}.footprints] in data.toml must be a table"
        )

    raw = footprints.get("time", [])
    if not isinstance(raw, list) or not all(isinstance(x, str) for x in raw):
        raise ValueError(
            f"Invalid '{key}.footprints.time' in data.toml: "
            "expected list of strings"
        )

    return [TimeFrame.from_key(item) for item in raw]


def _parse_tick_footprints(key: str, section: dict[str, object]) -> list[int]:
    footprints = section.get("footprints")
    if footprints is None:
        return []

    if not isinstance(footprints, dict):
        raise ValueError(
            f"Section [{key}.footprints] in data.toml must be a table"
        )

    raw = footprints.get("tick", [])
    if not isinstance(raw, list) or not all(
        isinstance(x, int) and not isinstance(x, bool) for x in raw
    ):
        raise ValueError(
            f"Invalid '{key}.footprints.tick' in data.toml: "
            "expected list of integers"
        )
    if any(x <= 0 for x in raw):
        raise ValueError(f"Values in '{key}.footprints.tick' must be > 0")

    return list(raw)


def _parse_volume_footprints(
    key: str, section: dict[str, object]
) -> list[int]:
    footprints = section.get("footprints")
    if footprints is None:
        return []

    if not isinstance(footprints, dict):
        raise ValueError(
            f"Section [{key}.footprints] in data.toml must be a table"
        )

    raw = footprints.get("volume", [])
    if not isinstance(raw, list) or not all(
        isinstance(x, int) and not isinstance(x, bool) for x in raw
    ):
        raise ValueError(
            f"Invalid '{key}.footprints.volume' in data.toml: "
            "expected list of integers"
        )
    if any(x <= 0 for x in raw):
        raise ValueError(f"Values in '{key}.footprints.volume' must be > 0")

    return list(raw)


def _parse_value_footprints(
    key: str, section: dict[str, object]
) -> list[int]:
    footprints = section.get("footprints")
    if footprints is None:
        return []

    if not isinstance(footprints, dict):
        raise ValueError(
            f"Section [{key}.footprints] in data.toml must be a table"
        )

    raw = footprints.get("value", [])
    if not isinstance(raw, list) or not all(
        isinstance(x, int) and not isinstance(x, bool) for x in raw
    ):
        raise ValueError(
            f"Invalid '{key}.footprints.value' in data.toml: "
            "expected list of integers"
        )
    if any(x <= 0 for x in raw):
        raise ValueError(f"Values in '{key}.footprints.value' must be > 0")

    return list(raw)
