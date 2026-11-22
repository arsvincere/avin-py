# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.timeframe import TimeFrame
from avin.workspace.data_toml import DataProviderSet, DataToml

_FULL_DATA_TOML = """
[bybit]
    instruments = [
        "BYBIT.PERPETUAL.BTCUSDT",
        "BYBIT.PERPETUAL.ETHUSDT",
    ]

[bybit.bars]
    history_years = 2
    timeframes = ["1M", "5M", "1H", "D"]

[bybit.ticks]
    history_years = 1

[bybit.footprints]
    time = ["1M", "5M"]
    tick = [100, 500]
    volume = [1000, 10_000]
    value = [100_000, 1_000_000]

[tbank]
    instruments = [
        "MOEX.SHARE.SBER",
        "MOEX.FUTURE.IMOEXF",
    ]
"""


class TestDataProviderSet:
    def test_valid_creation(self) -> None:
        dps = DataProviderSet(
            provider=DataProvider.BYBIT,
            instruments=[InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT")],
            bar_history_years=2,
            bar_timeframes=[TimeFrame.M1, TimeFrame.H1],
            tick_history_years=1,
            time_footprints=[TimeFrame.M5],
            tick_footprints=[100, 500],
            volume_footprints=[1000],
            value_footprints=[100_000],
        )
        assert dps.provider is DataProvider.BYBIT
        assert dps.bar_history_years == 2
        assert dps.tick_footprints == [100, 500]

    @pytest.mark.parametrize(
        ("kwargs_override", "exc_type", "match_msg"),
        [
            ({"provider": "bybit"}, TypeError, "Expected DataProvider"),
            (
                {"instruments": "BYBIT.PERPETUAL.BTCUSDT"},
                TypeError,
                "Expected list for 'instruments'",
            ),
            (
                {"instruments": ["BYBIT.PERPETUAL.BTCUSDT"]},
                TypeError,
                "Expected InstrumentId in 'instruments'",
            ),
            (
                {"bar_timeframes": ["1M"]},
                TypeError,
                "Expected TimeFrame in 'bar_timeframes'",
            ),
            (
                {"time_footprints": ["5M"]},
                TypeError,
                "Expected TimeFrame in 'time_footprints'",
            ),
            (
                {"bar_history_years": True},
                TypeError,
                "Expected int for 'bar_history_years'",
            ),
            (
                {"bar_history_years": -1},
                ValueError,
                "'bar_history_years' cannot be negative",
            ),
            (
                {"tick_history_years": -2},
                ValueError,
                "'tick_history_years' cannot be negative",
            ),
            (
                {"tick_footprints": [100, True]},
                TypeError,
                "Expected int in 'tick_footprints'",
            ),
            (
                {"tick_footprints": [100, 0]},
                ValueError,
                "Values in 'tick_footprints' must be > 0",
            ),
            (
                {"volume_footprints": [-50]},
                ValueError,
                "Values in 'volume_footprints' must be > 0",
            ),
            (
                {"value_footprints": [0]},
                ValueError,
                "Values in 'value_footprints' must be > 0",
            ),
        ],
    )
    def test_validation_errors(
        self,
        kwargs_override: dict[str, object],
        exc_type: type[Exception],
        match_msg: str,
    ) -> None:
        base_kwargs: dict[str, object] = {
            "provider": DataProvider.BYBIT,
            "instruments": [],
            "bar_history_years": 0,
            "bar_timeframes": [],
            "tick_history_years": 0,
            "time_footprints": [],
            "tick_footprints": [],
            "volume_footprints": [],
            "value_footprints": [],
        }
        base_kwargs.update(kwargs_override)

        with pytest.raises(exc_type, match=match_msg):
            DataProviderSet(**base_kwargs)  # type: ignore[arg-type]


class TestDataToml:
    def test_load_full_and_minimal_provider_sections(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text(_FULL_DATA_TOML, encoding="utf-8")

        manifest = DataToml(toml_file)

        assert manifest.path == toml_file.resolve()
        assert str(manifest) == str(toml_file.resolve())
        assert manifest.providers == [DataProvider.BYBIT, DataProvider.TBANK]
        assert len(manifest.sets) == 2

        # Полная секция [bybit]
        bybit = manifest.get_set(DataProvider.BYBIT)
        assert bybit is not None
        assert bybit.instruments == [
            InstrumentId.parse("BYBIT.PERPETUAL.BTCUSDT"),
            InstrumentId.parse("BYBIT.PERPETUAL.ETHUSDT"),
        ]
        assert bybit.bar_history_years == 2
        assert bybit.bar_timeframes == [
            TimeFrame.M1,
            TimeFrame.M5,
            TimeFrame.H1,
            TimeFrame.DAY,
        ]
        assert bybit.tick_history_years == 1
        assert bybit.time_footprints == [TimeFrame.M1, TimeFrame.M5]
        assert bybit.tick_footprints == [100, 500]
        assert bybit.volume_footprints == [1000, 10_000]
        assert bybit.value_footprints == [100_000, 1_000_000]

        # Минимальная секция [tbank]
        # (без bars/ticks/footprints -> безопасные дефолты)
        tbank = manifest.get_set(DataProvider.TBANK)
        assert tbank is not None
        assert tbank.instruments == [
            InstrumentId.parse("MOEX.SHARE.SBER"),
            InstrumentId.parse("MOEX.FUTURE.IMOEXF"),
        ]
        assert tbank.bar_history_years == 0
        assert tbank.bar_timeframes == []
        assert tbank.tick_history_years == 0
        assert tbank.time_footprints == []
        assert tbank.tick_footprints == []
        assert tbank.volume_footprints == []
        assert tbank.value_footprints == []

        # Отсутствующий провайдер
        assert manifest.get_set(DataProvider.MOEXALGO) is None

    def test_sets_returns_defensive_copy(self, tmp_path: Path) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text(_FULL_DATA_TOML, encoding="utf-8")

        manifest = DataToml(toml_file)
        sets_copy = manifest.sets
        sets_copy.clear()

        assert len(manifest.sets) == 2

    @pytest.mark.parametrize("non_path", ["data.toml", None, 123])
    def test_init_non_path_raises_type_error(self, non_path: object) -> None:
        expected_type = type(non_path).__name__
        with pytest.raises(
            TypeError, match=f"Expected Path, got {expected_type}"
        ):
            DataToml(non_path)  # type: ignore[arg-type]

    def test_missing_file_raises_file_not_found(self, tmp_path: Path) -> None:
        with pytest.raises(
            FileNotFoundError, match="Data manifest file not found"
        ):
            DataToml(tmp_path / "data.toml")

    def test_invalid_toml_syntax_raises_decode_error(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text("[bybit\nbroken = ", encoding="utf-8")

        with pytest.raises(tomllib.TOMLDecodeError):
            DataToml(toml_file)

    def test_unknown_provider_section_raises_value_error(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text(
            '[binance]\ninstruments = ["BYBIT.PERPETUAL.BTCUSDT"]\n',
            encoding="utf-8",
        )

        with pytest.raises(
            ValueError, match="Unknown DataProvider 'binance'"
        ):
            DataToml(toml_file)

    @pytest.mark.parametrize(
        ("toml_content", "expected_match"),
        [
            (
                'bybit = "not_a_table"',
                "Section \\[bybit\\] in data.toml must be a table",
            ),
            ("[bybit]\n", "Missing or invalid 'bybit.instruments'"),
            (
                '[bybit]\ninstruments = "BYBIT.PERPETUAL.BTCUSDT"',
                "Missing or invalid 'bybit.instruments'",
            ),
            ('[bybit]\ninstruments = ["INVALID_ID"]', "Invalid InstrumentId"),
            (
                '[bybit]\ninstruments = []\nbars = "not_a_table"',
                "Section \\[bybit.bars\\] in data.toml must be a table",
            ),
            (
                "[bybit]\ninstruments = []\n"
                '[bybit.bars]\nhistory_years = "2"',
                "Invalid 'bybit.bars.history_years'",
            ),
            (
                "[bybit]\ninstruments = []\n"
                "[bybit.bars]\nhistory_years = true",
                "Invalid 'bybit.bars.history_years'",
            ),
            (
                "[bybit]\ninstruments = []\n[bybit.bars]\nhistory_years = -1",
                "'bybit.bars.history_years' cannot be negative",
            ),
            (
                '[bybit]\ninstruments = []\n[bybit.bars]\ntimeframes = "1M"',
                "Invalid 'bybit.bars.timeframes'",
            ),
            (
                "[bybit]\ninstruments = []\n"
                '[bybit.bars]\ntimeframes = ["99M"]',
                "Unknown TimeFrame",
            ),
            (
                '[bybit]\ninstruments = []\nticks = "not_a_table"',
                "Section \\[bybit.ticks\\] in data.toml must be a table",
            ),
            (
                "[bybit]\ninstruments = []\n"
                "[bybit.ticks]\nhistory_years = -3",
                "'bybit.ticks.history_years' cannot be negative",
            ),
            (
                '[bybit]\ninstruments = []\nfootprints = "not_a_table"',
                "Section \\[bybit.footprints\\] in data.toml must be a table",
            ),
            (
                "[bybit]\ninstruments = []\n"
                "[bybit.footprints]\ntime = [1, 5]",
                "Invalid 'bybit.footprints.time'",
            ),
            (
                "[bybit]\ninstruments = []\n"
                '[bybit.footprints]\ntick = ["100"]',
                "Invalid 'bybit.footprints.tick'",
            ),
            (
                "[bybit]\ninstruments = []\n[bybit.footprints]\ntick = [0]",
                "Values in 'bybit.footprints.tick' must be > 0",
            ),
            (
                "[bybit]\ninstruments = []\n"
                "[bybit.footprints]\nvolume = [-100]",
                "Values in 'bybit.footprints.volume' must be > 0",
            ),
            (
                "[bybit]\ninstruments = []\n"
                "[bybit.footprints]\nvalue = [true]",
                "Invalid 'bybit.footprints.value'",
            ),
        ],
    )
    def test_invalid_toml_structure_and_values(
        self, tmp_path: Path, toml_content: str, expected_match: str
    ) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text(toml_content, encoding="utf-8")

        with pytest.raises(ValueError, match=expected_match):
            DataToml(toml_file)

    def test_get_set_invalid_type_raises_type_error(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "data.toml"
        toml_file.write_text(_FULL_DATA_TOML, encoding="utf-8")
        manifest = DataToml(toml_file)

        with pytest.raises(TypeError, match="Expected DataProvider, got str"):
            manifest.get_set("bybit")  # type: ignore[arg-type]
