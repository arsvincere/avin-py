# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import json
from pathlib import Path

import avin.storage.helper as helper
import polars as pl
import pytest


def test_atomic_write_json_creates_file_and_cleans_tmp(
    tmp_path: Path,
) -> None:
    target = tmp_path / "nested" / "data.json"
    helper.atomic_write_json({"ok": True, "name": "Тест"}, target)

    assert target.is_file()
    assert not target.with_name("data.json.tmp").exists()
    assert json.loads(target.read_text(encoding="utf-8")) == {
        "ok": True,
        "name": "Тест",
    }

    with pytest.raises(TypeError):
        helper.atomic_write_json({"bad": {1, 2}}, target)

    assert not target.with_name("data.json.tmp").exists()


def test_atomic_write_parquet_creates_file_and_cleans_tmp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "nested" / "bars.parquet"
    df = pl.DataFrame({"a": [1, 2]})

    helper.atomic_write_parquet(df, target)

    assert target.is_file()
    assert not target.with_name("bars.parquet.tmp").exists()
    assert pl.read_parquet(target).equals(df)

    def boom(self: pl.DataFrame, path: Path) -> None:
        path.write_text("partial", encoding="utf-8")
        raise RuntimeError("disk error")

    monkeypatch.setattr(pl.DataFrame, "write_parquet", boom)
    with pytest.raises(RuntimeError, match="disk error"):
        helper.atomic_write_parquet(df, target)

    assert not target.with_name("bars.parquet.tmp").exists()


def test_prune_empty_dirs_behavior(tmp_path: Path) -> None:
    keep = tmp_path / "keep"
    keep.mkdir()
    (keep / "marker.txt").write_text("x", encoding="utf-8")

    deep = keep / "empty1" / "empty2"
    deep.mkdir(parents=True)
    missing = deep / "nonexistent"

    helper.prune_empty_dirs(missing, tmp_path)

    assert not deep.exists()
    assert not (keep / "empty1").exists()
    assert keep.is_dir()
    assert tmp_path.is_dir()
