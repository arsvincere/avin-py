# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from enum import StrEnum


class DataKind(StrEnum):
    DF = "parquet"
    JSON = "json"
    TEXT = "txt"
    BIN = "bin"
