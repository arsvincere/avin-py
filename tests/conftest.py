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
from avin.runtime.context import Context
from avin.service.facade import Service
from avin.workspace.root import Workspace


@pytest.fixture
def tmp_workspace(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[Workspace]:
    Workspace._reset()
    cfg_dir = tmp_path / "cfg"
    cfg_dir.mkdir(parents=True)

    (tmp_path / "AVIN.toml").write_text(
        "[dirs]\n"
        'cfg = "cfg"\n'
        'log = "log"\n'
        'market_data = "market_data"\n'
        'instruments = "instruments"\n'
        'watchlist = "watchlist"\n'
        'analytics = "analytics"\n'
        'search = "search"\n'
        'terminal = "terminal"\n'
        'test = "test"\n',
        encoding="utf-8",
    )
    (cfg_dir / "config.toml").write_text(
        "[log]\n"
        'level = "off"\n'
        "history = 7\n"
        "[default]\n"
        'venue = "bybit"\n'
        'watchlist = "default"\n'
        'timeframe = "1H"\n'
        "bars_count = 500\n"
        "tick_days = 5\n"
        "[terminal]\n"
        'venue = "bybit"\n'
        'account = "Bybit Main"\n'
        'watchlist = "default"\n'
        'timeframe = "1H"\n'
        "bars_count = 500\n"
        "tick_days = 5\n"
        "[data]\n"
        'provider = "bybit"\n',
        encoding="utf-8",
    )
    (cfg_dir / "data.toml").write_text("", encoding="utf-8")
    (cfg_dir / "secret.toml").write_text("", encoding="utf-8")

    monkeypatch.setenv("AVIN_WORKSPACE", str(tmp_path))
    wsp = Workspace.open()
    try:
        yield wsp
    finally:
        Workspace._reset()


@pytest.fixture
def tmp_ctx(tmp_workspace: Workspace) -> Iterator[Context]:
    ctx = Context(tmp_workspace, Service(tmp_workspace))
    Context.set_default(ctx)
    try:
        yield ctx
    finally:
        Context.reset()
