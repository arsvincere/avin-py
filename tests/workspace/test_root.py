# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from avin.domain.data.provider import Provider
from avin.workspace.root import Workspace

_AVIN_TOML = """
[dirs]
cfg = "cfg"
log = ".log"
market_data = "data"
instruments = "data/instruments"
watchlist = "watchlist"
analytics = "analytics"
search = "search"
test = "test"
terminal = "terminal"
"""

_CONFIG_TOML = """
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

_DATA_TOML = """
[tbank]
instruments = ["MOEX.SHARE.SBER"]
"""

_SECRET_TOML = """
tbank_token = "test_token"
"""


def _create_workspace_files(root: Path) -> Path:
    avin_file = root / "AVIN.toml"
    avin_file.write_text(_AVIN_TOML, encoding="utf-8")

    cfg_dir = root / "cfg"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.toml").write_text(_CONFIG_TOML, encoding="utf-8")
    (cfg_dir / "data.toml").write_text(_DATA_TOML, encoding="utf-8")
    (cfg_dir / "secret.toml").write_text(_SECRET_TOML, encoding="utf-8")

    return avin_file


@pytest.fixture(autouse=True)
def reset_workspace() -> Iterator[None]:
    Workspace._reset()
    yield
    Workspace._reset()


class TestWorkspace:
    def test_load_from_current_directory_and_singleton_behavior(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _create_workspace_files(tmp_path)
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("AVIN_WORKSPACE", raising=False)

        ws1 = Workspace.open()
        ws2 = Workspace.open()

        assert ws1 is ws2
        assert str(ws1) == f"Workspace({tmp_path.resolve()})"
        assert ws1.dirs.root == tmp_path.resolve()
        assert ws1.cfg.data.provider == Provider.TBANK
        assert ws1.data.providers == [Provider.TBANK]
        assert ws1.secret.tbank_token == "test_token"

    def test_load_from_env_var_directory_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws_dir = tmp_path / "my_ws"
        ws_dir.mkdir()
        _create_workspace_files(ws_dir)

        empty_cwd = tmp_path / "other_cwd"
        empty_cwd.mkdir()
        monkeypatch.chdir(empty_cwd)
        monkeypatch.setenv("AVIN_WORKSPACE", str(ws_dir))

        ws = Workspace.open()
        assert ws.dirs.root == ws_dir.resolve()

    def test_load_from_env_var_file_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        ws_dir = tmp_path / "my_ws"
        ws_dir.mkdir()
        avin_file = _create_workspace_files(ws_dir)

        empty_cwd = tmp_path / "other_cwd"
        empty_cwd.mkdir()
        monkeypatch.chdir(empty_cwd)
        monkeypatch.setenv("AVIN_WORKSPACE", str(avin_file))

        ws = Workspace.open()
        assert ws.dirs.path == avin_file.resolve()

    def test_cwd_has_priority_over_env_var(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        cwd_ws = tmp_path / "cwd_ws"
        env_ws = tmp_path / "env_ws"
        cwd_ws.mkdir()
        env_ws.mkdir()
        _create_workspace_files(cwd_ws)
        _create_workspace_files(env_ws)

        monkeypatch.chdir(cwd_ws)
        monkeypatch.setenv("AVIN_WORKSPACE", str(env_ws))

        ws = Workspace.open()
        assert ws.dirs.root == cwd_ws.resolve()

    def test_not_found_anywhere_raises_file_not_found(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("AVIN_WORKSPACE", raising=False)

        with pytest.raises(FileNotFoundError, match="not found in current"):
            Workspace.open()

    def test_invalid_env_var_path_raises_file_not_found(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path / "missing_ws"))

        with pytest.raises(FileNotFoundError, match="AVIN_WORKSPACE"):
            Workspace.open()

    def test_direct_instantiation_raises_runtime_error(self) -> None:
        with pytest.raises(RuntimeError, match="Use Workspace.get\\(\\)"):
            Workspace(object())
