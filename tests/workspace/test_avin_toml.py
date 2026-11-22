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
from avin.workspace.avin_toml import AvinToml

_VALID_TOML = """
[dirs]
cfg = "cfg"
log = ".log"
market_data = "data"
instruments = "data/instruments"
search = "search"
test = "test"
watchlist = "watchlist"
"""


class TestAvinToml:
    def test_load_relative_paths(self, tmp_path: Path) -> None:
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text(_VALID_TOML, encoding="utf-8")

        cfg = AvinToml(toml_file)

        assert cfg.path == toml_file.resolve()
        assert cfg.root == tmp_path.resolve()
        assert str(cfg) == str(toml_file.resolve())

        assert cfg.cfg == (tmp_path / "cfg").resolve()
        assert cfg.log == (tmp_path / ".log").resolve()
        assert cfg.market_data == (tmp_path / "data").resolve()
        assert cfg.instruments == (tmp_path / "data/instruments").resolve()
        assert cfg.search == (tmp_path / "search").resolve()
        assert cfg.test == (tmp_path / "test").resolve()
        assert cfg.watchlist == (tmp_path / "watchlist").resolve()

    def test_load_mixed_relative_and_absolute_paths(
        self, tmp_path: Path
    ) -> None:
        external_cfg = (tmp_path / "home_config" / "avin").resolve()
        external_data = (tmp_path / "external_hdd" / "market_data").resolve()

        content = f"""
        [dirs]
        cfg = "{external_cfg.as_posix()}"
        log = ".log"
        market_data = "{external_data.as_posix()}"
        instruments = "data/instruments"
        search = "search"
        test = "test"
        watchlist = "watchlist"
        """
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text(content, encoding="utf-8")

        cfg = AvinToml(toml_file)

        assert cfg.cfg == external_cfg
        assert cfg.market_data == external_data
        assert cfg.log == (tmp_path / ".log").resolve()

    @pytest.mark.parametrize("non_path", ["AVIN.toml", None, 123])
    def test_init_non_path_raises_type_error(self, non_path: object) -> None:
        expected_type = type(non_path).__name__
        with pytest.raises(
            TypeError, match=f"Expected Path, got {expected_type}"
        ):
            AvinToml(non_path)  # type: ignore[arg-type]

    def test_missing_file_raises_file_not_found(self, tmp_path: Path) -> None:
        missing = tmp_path / "AVIN.toml"
        with pytest.raises(
            FileNotFoundError, match="Workspace file not found"
        ):
            AvinToml(missing)

    def test_directory_instead_of_file_raises_file_not_found(
        self, tmp_path: Path
    ) -> None:
        with pytest.raises(
            FileNotFoundError, match="Workspace file not found"
        ):
            AvinToml(tmp_path)

    def test_invalid_toml_syntax_raises_decode_error(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text("[dirs\nbroken = ", encoding="utf-8")

        with pytest.raises(tomllib.TOMLDecodeError):
            AvinToml(toml_file)

    def test_missing_dirs_section_raises_value_error(
        self, tmp_path: Path
    ) -> None:
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text('title = "AVIN"\n', encoding="utf-8")

        with pytest.raises(
            ValueError, match="Missing or invalid \\[dirs\\] section"
        ):
            AvinToml(toml_file)

    @pytest.mark.parametrize(
        "missing_key",
        [
            "cfg",
            "log",
            "market_data",
            "instruments",
            "search",
            "test",
            "watchlist",
        ],
    )
    def test_missing_required_dir_raises_value_error(
        self, tmp_path: Path, missing_key: str
    ) -> None:
        lines = [
            line
            for line in _VALID_TOML.strip().splitlines()
            if not line.startswith(f"{missing_key} =")
        ]
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text("\n".join(lines), encoding="utf-8")

        with pytest.raises(
            ValueError,
            match=f"Missing or invalid path for 'dirs.{missing_key}'",
        ):
            AvinToml(toml_file)

    @pytest.mark.parametrize("bad_value", ['""', '"   "', "123", "true"])
    def test_empty_or_non_str_dir_value_raises_value_error(
        self, tmp_path: Path, bad_value: str
    ) -> None:
        content = _VALID_TOML.replace('cfg = "cfg"', f"cfg = {bad_value}")
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text(content, encoding="utf-8")

        with pytest.raises(
            ValueError, match="Missing or invalid path for 'dirs.cfg'"
        ):
            AvinToml(toml_file)

    @pytest.mark.parametrize(
        "unexpanded_path",
        [
            "~/.config/avin",
            "$HOME/avin",
            "${HOME}/avin",
            "data/$USER",
        ],
    )
    def test_path_expansion_syntax_raises_value_error(
        self, tmp_path: Path, unexpanded_path: str
    ) -> None:
        content = _VALID_TOML.replace(
            'cfg = "cfg"', f'cfg = "{unexpanded_path}"'
        )
        toml_file = tmp_path / "AVIN.toml"
        toml_file.write_text(content, encoding="utf-8")

        with pytest.raises(
            ValueError, match="Path expansion is not supported for 'dirs.cfg'"
        ):
            AvinToml(toml_file)
