# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import avin.cli.instruments as instruments_cli
import avin.service.instrument.service as service_mod
import pytest
from avin.cli.instruments import instruments
from avin.data.bybit.facade import BybitProvider
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.instrument_pack import InstrumentPack
from avin.domain.instrument.category import Category
from avin.domain.instrument.exchange import Exchange
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.instrument.instrument_info import InstrumentInfo
from avin.domain.price import Price
from avin.domain.quantity import Quantity
from avin.service.instrument.service import InstrumentService
from avin.storage.instrument import InstrumentStorage
from avin.storage.instrument_key import InstrumentKey
from avin.workspace import Workspace
from click.testing import CliRunner


@dataclass(frozen=True, slots=True)
class _FakeDataCfg:
    providers: list[DataProvider]


@dataclass(frozen=True, slots=True)
class _FakeWorkspace:
    data: _FakeDataCfg


def _instrument(
    provider: DataProvider = DataProvider.BYBIT,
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
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[CliRunner, InstrumentStorage, list[DataProvider]]:
    monkeypatch.setattr(service_mod, "_cache", {})
    storage = InstrumentStorage(tmp_path)
    configured = [DataProvider.BYBIT]

    monkeypatch.setattr(
        instruments_cli.Service,
        "instrument",
        classmethod(lambda cls, st=None: InstrumentService(storage)),
    )
    monkeypatch.setattr(
        Workspace,
        "get",
        classmethod(
            lambda cls: _FakeWorkspace(_FakeDataCfg(providers=configured))
        ),
    )
    return CliRunner(), storage, configured


def test_cache_single_provider_and_empty_config(
    env: tuple[CliRunner, InstrumentStorage, list[DataProvider]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner, storage, configured = env
    pack = InstrumentPack(
        DataProvider.BYBIT,
        Exchange.BYBIT,
        Category.CRYPTO,
        [_instrument(iid="BYBIT.CRYPTO.BTCUSDT")],
    )
    monkeypatch.setattr(
        BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: [pack]),
    )

    res = runner.invoke(instruments, ["cache", "-p", "bybit"])
    assert res.exit_code == 0
    assert "Caching instruments for Bybit..." in res.output
    assert "Total cached:" in res.output
    assert storage.is_exist(
        InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO)
    )

    configured.clear()
    res_empty = runner.invoke(instruments, ["cache"])
    assert res_empty.exit_code == 0
    assert "No providers configured in data.toml." in res_empty.output


def test_cache_batch_continues_on_error_and_exits_one(
    env: tuple[CliRunner, InstrumentStorage, list[DataProvider]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    runner, _, configured = env
    configured[:] = [DataProvider.TBANK, DataProvider.BYBIT]
    pack = InstrumentPack(
        DataProvider.BYBIT,
        Exchange.BYBIT,
        Category.CRYPTO,
        [_instrument(iid="BYBIT.CRYPTO.BTCUSDT")],
    )
    monkeypatch.setattr(
        BybitProvider,
        "fetch_instruments",
        classmethod(lambda cls: [pack]),
    )

    res = runner.invoke(instruments, ["cache"])
    assert res.exit_code == 1
    assert "T-Bank provider is not implemented yet" in res.output
    assert "Caching instruments for Bybit..." in res.output
    assert "Total cached:" in res.output


def test_info_and_prune(
    env: tuple[CliRunner, InstrumentStorage, list[DataProvider]],
) -> None:
    runner, storage, configured = env
    res_empty = runner.invoke(instruments, ["info"])
    assert res_empty.exit_code == 0
    assert "No cached instruments found." in res_empty.output

    bybit_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    tbank_key = InstrumentKey(
        DataProvider.TBANK, Exchange.MOEX, Category.SHARE
    )
    storage.save(bybit_key, [_instrument(iid="BYBIT.CRYPTO.BTCUSDT")])
    storage.save(
        tbank_key,
        [_instrument(DataProvider.TBANK, "MOEX.SHARE.SBER", "Sber")],
    )

    res_info = runner.invoke(instruments, ["info"])
    assert res_info.exit_code == 0
    assert "Bybit" in res_info.output
    assert "T-Bank" in res_info.output

    configured[:] = [DataProvider.BYBIT]
    res_prune = runner.invoke(instruments, ["prune"])
    assert res_prune.exit_code == 0
    assert "Pruned cached instruments for: T-Bank." in res_prune.output
    assert not storage.is_exist(tbank_key)
    assert storage.is_exist(bybit_key)


def test_delete_confirmation_and_force(
    env: tuple[CliRunner, InstrumentStorage, list[DataProvider]],
) -> None:
    runner, storage, _ = env
    key = InstrumentKey(DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO)
    storage.save(key, [_instrument(iid="BYBIT.CRYPTO.BTCUSDT")])

    res_abort = runner.invoke(
        instruments, ["delete", "-p", "bybit"], input="n\n"
    )
    assert res_abort.exit_code == 1
    assert storage.is_exist(key)

    res_ok = runner.invoke(instruments, ["delete", "-p", "bybit", "-Y"])
    assert res_ok.exit_code == 0
    assert "Deleted cached instruments for Bybit." in res_ok.output
    assert not storage.is_exist(key)


def test_list_and_search(
    env: tuple[CliRunner, InstrumentStorage, list[DataProvider]],
) -> None:
    runner, storage, _ = env
    bybit_key = InstrumentKey(
        DataProvider.BYBIT, Exchange.BYBIT, Category.CRYPTO
    )
    tbank_key = InstrumentKey(
        DataProvider.TBANK, Exchange.MOEX, Category.SHARE
    )
    storage.save(
        bybit_key,
        [
            _instrument(iid="BYBIT.CRYPTO.BTCUSDT", name="Bitcoin"),
            _instrument(iid="BYBIT.CRYPTO.ETHUSDT", name="Ethereum"),
        ],
    )
    storage.save(
        tbank_key,
        [_instrument(DataProvider.TBANK, "MOEX.SHARE.SBER", "Sberbank")],
    )

    res_list = runner.invoke(instruments, ["list", "-p", "bybit", "-l", "1"])
    assert res_list.exit_code == 0
    lines = res_list.output.strip().splitlines()
    assert lines == ["BYBIT.CRYPTO.BTCUSDT", "... (1 of 2)"]

    res_search = runner.invoke(instruments, ["search", "sber"])
    assert res_search.exit_code == 0
    assert res_search.output.strip() == "T-Bank: MOEX.SHARE.SBER"

    res_none = runner.invoke(instruments, ["search", "unknown"])
    assert res_none.exit_code == 0
    assert "No instruments matching 'unknown'." in res_none.output
