# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

import re
from dataclasses import dataclass

_TICKER_PATTERN = re.compile(r"^[A-Z0-9][A-Z0-9._-]*$")


@dataclass(frozen=True, slots=True)
class Ticker:
    value: str

    def __post_init__(self) -> None:
        if not isinstance(self.value, str):
            raise TypeError(f"Expected str, got {type(self.value).__name__}")

        normalized = self.value.strip().upper()
        if not normalized:
            raise ValueError("Ticker cannot be empty")

        if not _TICKER_PATTERN.match(normalized):
            raise ValueError(
                f"Invalid ticker '{self.value}'. "
                "Allowed characters: A-Z, 0-9, '.', '-', '_'"
            )

        object.__setattr__(self, "value", normalized)

    def __str__(self) -> str:
        return self.value

    def key(self) -> str:
        return self.value.lower()

    @classmethod
    def from_key(cls, key: str) -> Ticker:
        return cls(key)
