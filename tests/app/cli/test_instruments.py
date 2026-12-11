# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import pytest
from avin.app.cli.instruments import instruments
from avin.data.bybit.facade import BybitProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.data.provider import Provider
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.market.price import Price
from avin.domain.market.quantity import Quantity
from avin.runtime.context import Context
from avin.service.facade import Service
from avin.storage.analytics_storage import AnalyticsStorage
from avin.storage.data import DataStorage
from avin.storage.instruments import InstrumentsStorage
from avin.storage.instruments_key import InstrumentsKey
from avin.storage.terminal import TerminalStorage
from avin.storage.watchlist import WatchlistStorage
from avin.workspace.root import Workspace
from click.testing import CliRunner


@dataclass(frozen=True, slots=True)
class _FakeDataCfg:
    providers: list[Provider]


@dataclass(frozen=True, slots=True)
class _FakeWorkspace:
    data: _FakeDataCfg


def _instrument(
    provider: Provider = Provider.BYBIT,
    iid: str = "BYBIT.PERPETUAL.BTCUSDT",
    name: str = "BTCUSDT",
) -> InstrumentInfo:
    return InstrumentInfo(
        provider=provider,
        iid=InstrumentId.parse(iid),
        name=name,
        currency="USDT",
        price_step=Price(0.1),
        quantity_step=Quantity(0.001),
        raw_info={"symbol": name},
    )


@pytest.fixture
def env(
    tmp_path: Path,
) -> tuple[CliRunner, InstrumentsStorage, list[Provider], Context]:
    inst_storage = InstrumentsStorage(tmp_path / "instruments")
    data_storage = DataStorage(tmp_path / "market_data")
    analytics_storage = AnalyticsStorage(tmp_path / "analytics")
    watchlist_storage = WatchlistStorage(tmp_path / "watchlist")
    terminal_storage = TerminalStorage(tmp_path / "terminal")
    configured = [Provider.BYBIT]

    ws = cast(Workspace, _FakeWorkspace(_FakeDataCfg(providers=configured)))
    service = Service(
        instruments_storage=inst_storage,
        data_storage=data_storage,
        analytics_storage=analytics_storage,
        watchlist_storage=watchlist_storage,
        terminal_storage=terminal_storage,
    )
    ctx = Context(ws, service)
    return CliRunner(), inst_storage, configured, ctx


def test_cache_single_provider_and_empty_config(
    env: tuple[CliRunner, InstrumentsStorage, list[Provider], Context],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner, storage, configured, ctx = env
    pack = InstrumentPack(
        Provider.BYBIT,
        Exchange.BYBIT,
        Category.SPOT,
        [_instrument(iid="BYBIT.SPOT.BTCUSDT")],
    )
    monkeypatch.setattr(
        BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: [pack]),
    )

    res = runner.invoke(instruments, ["cache", "-p", "bybit"], obj=ctx)
    assert res.exit_code == 0
    assert "Caching instruments for Bybit..." in res.output
    assert "Total cached:" in res.output
    assert storage.is_exist(
        InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    )

    configured.clear()
    res_empty = runner.invoke(instruments, ["cache"], obj=ctx)
    assert res_empty.exit_code == 0
    assert "No providers configured in data.toml." in res_empty.output


def test_cache_batch_continues_on_error_and_exits_one(
    env: tuple[CliRunner, InstrumentsStorage, list[Provider], Context],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner, _, configured, ctx = env
    configured[:] = [Provider.TBANK, Provider.BYBIT]
    pack = InstrumentPack(
        Provider.BYBIT,
        Exchange.BYBIT,
        Category.SPOT,
        [_instrument(iid="BYBIT.SPOT.BTCUSDT")],
    )
    monkeypatch.setattr(
        BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: [pack]),
    )

    res = runner.invoke(instruments, ["cache"], obj=ctx)
    assert res.exit_code == 1
    assert "T-Bank provider is not implemented yet" in res.output
    assert "Caching instruments for Bybit..." in res.output
    assert "Total cached:" in res.output


def test_info_and_prune(
    env: tuple[CliRunner, InstrumentsStorage, list[Provider], Context],
) -> None:
    runner, storage, configured, ctx = env
    res_empty = runner.invoke(instruments, ["info"], obj=ctx)
    assert res_empty.exit_code == 0
    assert "No cached instruments found." in res_empty.output

    bybit_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    tbank_key = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    storage.save(bybit_key, [_instrument(iid="BYBIT.SPOT.BTCUSDT")])
    storage.save(
        tbank_key,
        [_instrument(Provider.TBANK, "MOEX.SHARE.SBER", "Sber")],
    )

    res_info = runner.invoke(instruments, ["info"], obj=ctx)
    assert res_info.exit_code == 0
    assert "Bybit" in res_info.output
    assert "T-Bank" in res_info.output

    configured[:] = [Provider.BYBIT]
    res_prune = runner.invoke(instruments, ["prune"], obj=ctx)
    assert res_prune.exit_code == 0
    assert "Pruned cached instruments for: T-Bank." in res_prune.output
    assert not storage.is_exist(tbank_key)
    assert storage.is_exist(bybit_key)


def test_delete_confirmation_and_force(
    env: tuple[CliRunner, InstrumentsStorage, list[Provider], Context],
) -> None:
    runner, storage, _, ctx = env
    key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    storage.save(key, [_instrument(iid="BYBIT.SPOT.BTCUSDT")])

    res_abort = runner.invoke(
        instruments, ["delete", "-p", "bybit"], input="n\n", obj=ctx
    )
    assert res_abort.exit_code == 1
    assert storage.is_exist(key)

    res_ok = runner.invoke(
        instruments, ["delete", "-p", "bybit", "-Y"], obj=ctx
    )
    assert res_ok.exit_code == 0
    assert "Deleted cached instruments for Bybit." in res_ok.output
    assert not storage.is_exist(key)


def test_list_and_search(
    env: tuple[CliRunner, InstrumentsStorage, list[Provider], Context],
) -> None:
    runner, storage, _, ctx = env
    bybit_key = InstrumentsKey(Provider.BYBIT, Exchange.BYBIT, Category.SPOT)
    tbank_key = InstrumentsKey(Provider.TBANK, Exchange.MOEX, Category.SHARE)
    storage.save(
        bybit_key,
        [
            _instrument(iid="BYBIT.SPOT.BTCUSDT", name="Bitcoin"),
            _instrument(iid="BYBIT.SPOT.ETHUSDT", name="Ethereum"),
        ],
    )
    storage.save(
        tbank_key,
        [_instrument(Provider.TBANK, "MOEX.SHARE.SBER", "Sberbank")],
    )

    res_list = runner.invoke(
        instruments, ["list", "-p", "bybit", "-l", "1"], obj=ctx
    )
    assert res_list.exit_code == 0
    lines = res_list.output.strip().splitlines()
    assert lines == ["BYBIT.SPOT.BTCUSDT", "... (1 of 2)"]

    res_search = runner.invoke(instruments, ["search", "sber"], obj=ctx)
    assert res_search.exit_code == 0
    assert res_search.output.strip() == "T-Bank: MOEX.SHARE.SBER"

    res_none = runner.invoke(instruments, ["search", "unknown"], obj=ctx)
    assert res_none.exit_code == 0
    assert "No instruments matching 'unknown'." in res_none.output
