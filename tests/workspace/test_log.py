# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import logging
import re
from collections.abc import Iterator
from pathlib import Path

import pytest
from avin.workspace.log import setup_logging
from avin.workspace.root import Workspace


def _create_workspace(root: Path, log_level: str = "debug") -> Workspace:
    (root / "AVIN.toml").write_text(
        "[dirs]\n"
        'cfg = "cfg"\n'
        'log = ".log"\n'
        'market_data = "data"\n'
        'instruments = "data/instruments"\n'
        'watchlist = "watchlist"\n'
        'analytics = "analytics"\n'
        'terminal = "terminal"\n'
        'search = "search"\n'
        'test = "test"\n',
        encoding="utf-8",
    )

    cfg_dir = root / "cfg"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    (cfg_dir / "config.toml").write_text(
        "[log]\n"
        f'level = "{log_level}"\n'
        "history = 7\n"
        "[default]\n"
        'venue = "bybit"\n'
        'watchlist = "trio"\n'
        'timeframe = "1H"\n'
        "bars_count = 5000\n"
        "tick_days = 7\n"
        "[terminal]\n"
        'venue = "bybit"\n'
        'account = "Bybit Main"\n'
        'watchlist = "trio"\n'
        'timeframe = "1H"\n'
        "bars_count = 2000\n"
        "tick_days = 7\n"
        "[data]\n"
        'provider = "tbank"\n',
        encoding="utf-8",
    )
    (cfg_dir / "data.toml").write_text("", encoding="utf-8")
    (cfg_dir / "secret.toml").write_text("", encoding="utf-8")

    return Workspace.open()


@pytest.fixture(autouse=True)
def cleanup_logging() -> Iterator[None]:
    Workspace._reset()
    yield
    logger = logging.getLogger("avin")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
    logger.disabled = False
    Workspace._reset()


class TestLogging:
    def test_console_and_file_output_formats(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.chdir(tmp_path)
        wsp = _create_workspace(tmp_path, log_level="debug")
        setup_logging(wsp)

        child_log = logging.getLogger("avin.domain.test_component")
        child_log.debug("Debug message")
        child_log.info("Info message")

        # Проверка консольного вывода: "HH:MM:SS [LEVEL] message"
        captured = capsys.readouterr()
        lines = captured.out.strip().splitlines()
        assert len(lines) == 2
        assert re.match(
            r"^\d{2}:\d{2}:\d{2} \[DEBUG\] Debug message$", lines[0]
        )
        assert re.match(
            r"^\d{2}:\d{2}:\d{2} \[INFO\] Info message$", lines[1]
        )

        # Проверка файлового вывода: "module: YYYY-MM-DD HH:MM:SS [LEVEL] msg"
        log_file = wsp.dirs.log / "avin.log"
        assert log_file.is_file()
        file_lines = log_file.read_text(encoding="utf-8").strip().splitlines()
        assert len(file_lines) == 2
        assert re.match(
            r"^test_log: \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} "
            r"\[DEBUG\] Debug message$",
            file_lines[0],
        )

    def test_level_filtering(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.chdir(tmp_path)
        wsp = _create_workspace(tmp_path, log_level="warning")
        setup_logging(wsp)

        log = logging.getLogger("avin.core")
        log.debug("Hidden debug")
        log.info("Hidden info")
        log.warning("Visible warning")
        log.error("Visible error")

        captured = capsys.readouterr()
        assert "Hidden debug" not in captured.out
        assert "Hidden info" not in captured.out
        assert "[WARNING] Visible warning" in captured.out
        assert "[ERROR] Visible error" in captured.out

    def test_off_level_disables_logging_and_creates_no_file(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        monkeypatch.chdir(tmp_path)
        wsp = _create_workspace(tmp_path, log_level="off")
        logger = setup_logging(wsp)

        assert logger.disabled is True
        logging.getLogger("avin.core").critical("Should not appear")

        captured = capsys.readouterr()
        assert captured.out == ""
        assert not (wsp.dirs.log / "avin.log").exists()
