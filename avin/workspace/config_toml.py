# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import tomllib
from pathlib import Path

from avin.domain.data.data_provider import DataProvider

_LOG_LEVELS = ("off", "critical", "error", "warning", "info", "debug")


class ConfigToml:
    def __init__(self, path: Path) -> None:
        if not isinstance(path, Path):
            raise TypeError(f"Expected Path, got {type(path).__name__}")

        if not path.is_file():
            raise FileNotFoundError(f"Config file not found: {path}")

        self._path = path.resolve()

        with self._path.open("rb") as f:
            data = tomllib.load(f)

        self._parse_default(data)
        self._parse_log(data)

    def __str__(self) -> str:
        return str(self._path)

    @property
    def path(self) -> Path:
        return self._path

    @property
    def data_provider(self) -> DataProvider:
        return self._data_provider

    @property
    def watchlist(self) -> str:
        return self._watchlist

    @property
    def bars_count(self) -> int:
        return self._bars_count

    @property
    def tick_days(self) -> int:
        return self._tick_days

    @property
    def log_level(self) -> str:
        return self._log_level

    @property
    def log_history(self) -> int:
        return self._log_history

    def _parse_default(self, data: dict[str, object]) -> None:
        section = data.get("default")
        if not isinstance(section, dict):
            raise ValueError(
                "Missing or invalid [default] section in config.toml"
            )

        raw_data_provider = _read_str(section, "default.data_provider")
        self._data_provider = DataProvider.from_key(raw_data_provider)

        self._watchlist = _read_str(section, "default.watchlist")
        self._bars_count = _read_int(section, "default.bars_count", min_val=1)
        self._tick_days = _read_int(section, "default.tick_days", min_val=0)

    def _parse_log(self, data: dict[str, object]) -> None:
        section = data.get("log")
        if not isinstance(section, dict):
            raise ValueError(
                "Missing or invalid [log] section in config.toml"
            )

        raw_level = _read_str(section, "log.level")
        normalized = raw_level.lower()
        if normalized not in _LOG_LEVELS:
            raise ValueError(
                f"Invalid 'log.level' in config.toml: {normalized!r}. "
                f"Available: {', '.join(_LOG_LEVELS)}"
            )
        self._log_level = normalized

        self._log_history = _read_int(section, "log.history", min_val=0)


def _read_str(section: dict[str, object], full_key: str) -> str:
    key = full_key.split(".", maxsplit=1)[1]
    raw = section.get(key)
    if not isinstance(raw, str) or not raw.strip():
        raise ValueError(f"Missing or invalid '{full_key}' in config.toml")

    return raw.strip()


def _read_int(
    section: dict[str, object], full_key: str, *, min_val: int
) -> int:
    key = full_key.split(".", maxsplit=1)[1]
    raw = section.get(key)
    if not isinstance(raw, int) or isinstance(raw, bool):
        raise ValueError(
            f"Missing or invalid integer '{full_key}' in config.toml"
        )

    if raw < min_val:
        raise ValueError(
            f"Invalid '{full_key}' in config.toml: "
            f"expected >= {min_val}, got {raw}"
        )

    return raw
