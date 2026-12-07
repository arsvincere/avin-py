# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.data.provider import Provider
from avin.domain.market.venue import Venue
from avin.domain.time.timeframe import TimeFrame
from avin.workspace.config.toml import ConfigToml

_VALID_CONFIG_TOML = """
[log]
level = "debug"
history = 7

[default]
venue = "bybit"
watchlist = "trio"
timeframe = "1H"
bars_count = 5000
tick_days = 7

[terminal]
venue = "bybit"
account = "Bybit Main"
watchlist = "trio"
timeframe = "1H"
bars_count = 2000
tick_days = 7

[data]
provider = "tbank"
"""


class TestConfigToml:
    def test_load_valid_config(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text(_VALID_CONFIG_TOML, encoding="utf-8")

        cfg = ConfigToml(cfg_file)

        assert cfg.path == cfg_file.resolve()
        assert str(cfg) == str(cfg_file.resolve())

        assert cfg.log.level == "debug"
        assert cfg.log.history == 7

        assert cfg.default.venue == Venue.BYBIT
        assert cfg.default.watchlist == "trio"
        assert cfg.default.timeframe == TimeFrame.H1
        assert cfg.default.bars_count == 5000
        assert cfg.default.tick_days == 7

        assert cfg.terminal.venue == Venue.BYBIT
        assert cfg.terminal.account == "Bybit Main"
        assert cfg.terminal.watchlist == "trio"
        assert cfg.terminal.timeframe == TimeFrame.H1
        assert cfg.terminal.bars_count == 2000
        assert cfg.terminal.tick_days == 7

        assert cfg.data.provider == Provider.TBANK

    @pytest.mark.parametrize(
        "level",
        [
            "off",
            "critical",
            "error",
            "warning",
            "info",
            "debug",
            "INFO",
            "  Warning  ",
        ],
    )
    def test_valid_log_levels_normalized(
        self, tmp_path: Path, level: str
    ) -> None:
        content = _VALID_CONFIG_TOML.replace(
            'level = "debug"', f'level = "{level}"'
        )
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text(content, encoding="utf-8")

        cfg = ConfigToml(cfg_file)
        assert cfg.log.level == level.strip().lower()

    def test_zero_allowed_for_tick_days_and_log_history(
        self, tmp_path: Path
    ) -> None:
        content = _VALID_CONFIG_TOML.replace(
            "tick_days = 7", "tick_days = 0"
        ).replace("history = 7", "history = 0")
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text(content, encoding="utf-8")

        cfg = ConfigToml(cfg_file)
        assert cfg.default.tick_days == 0
        assert cfg.terminal.tick_days == 0
        assert cfg.log.history == 0

    def test_missing_file_raises_file_not_found(self, tmp_path: Path) -> None:
        missing = tmp_path / "config.toml"
        with pytest.raises(FileNotFoundError, match="Config file not found"):
            ConfigToml(missing)

    def test_invalid_toml_syntax_raises_value_error(
        self, tmp_path: Path
    ) -> None:
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text("[default\nbroken =", encoding="utf-8")

        with pytest.raises(ValueError, match="Error reading config.toml"):
            ConfigToml(cfg_file)

    @pytest.mark.parametrize(
        "section_name", ["log", "default", "terminal", "data"]
    )
    def test_missing_section_raises_value_error(
        self, tmp_path: Path, section_name: str
    ) -> None:
        content = _VALID_CONFIG_TOML.replace(f"[{section_name}]", "[other]")
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text(content, encoding="utf-8")

        with pytest.raises(
            ValueError,
            match=f"Missing or invalid \\[{section_name}\\] section",
        ):
            ConfigToml(cfg_file)

    @pytest.mark.parametrize(
        ("target_line", "replacement_line", "expected_key"),
        [
            ('level = "debug"', 'level = "trace"', "log.level"),
            ("history = 7", "history = -5", "log.history"),
            ("history = 7", "history = true", "log.history"),
            ('venue = "bybit"', 'venue = "unknown"', "Unknown venue"),
            ('watchlist = "trio"', 'watchlist = "   "', "default.watchlist"),
            ('timeframe = "1H"', 'timeframe = "99M"', "Unknown TimeFrame"),
            (
                "bars_count = 5000",
                'bars_count = "5000"',
                "default.bars_count",
            ),
            ("bars_count = 5000", "bars_count = true", "default.bars_count"),
            ("bars_count = 5000", "bars_count = 0", "default.bars_count"),
            ("tick_days = 7", "tick_days = -1", "default.tick_days"),
            ("tick_days = 7", "tick_days = false", "default.tick_days"),
            ('account = "Bybit Main"', 'account = ""', "terminal.account"),
            (
                "bars_count = 2000",
                "bars_count = 0",
                "terminal.bars_count",
            ),
            ('provider = "tbank"', 'provider = ""', "data.provider"),
            ('provider = "tbank"', "provider = 123", "data.provider"),
        ],
    )
    def test_invalid_field_values_raise_value_error(
        self,
        tmp_path: Path,
        target_line: str,
        replacement_line: str,
        expected_key: str,
    ) -> None:
        content = _VALID_CONFIG_TOML.replace(target_line, replacement_line)
        cfg_file = tmp_path / "config.toml"
        cfg_file.write_text(content, encoding="utf-8")

        with pytest.raises(ValueError, match=expected_key):
            ConfigToml(cfg_file)
