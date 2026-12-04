# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import enum


class Currency(enum.StrEnum):
    USDT = "USDT"
    USDC = "USDC"
    BTC = "BTC"
    ETH = "ETH"

    RUB = "RUB"
    USD = "USD"
    EUR = "EUR"
    CNY = "CNY"
