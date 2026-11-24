# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.data.data_provider import DataProvider
from avin.domain.data.market_data import MarketData
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.year import Year
from avin.storage.market_data_key import MarketDataKey

_IID = InstrumentId.parse("MOEX.SHARE.SBER")


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file"),
    [
        (
            MarketDataKey(DataProvider.TBANK),
            Path("tbank"),
            False,
        ),
        (
            MarketDataKey(DataProvider.TBANK, _IID),
            Path("tbank/moex/share/sber"),
            False,
        ),
        (
            MarketDataKey(DataProvider.TBANK, _IID, MarketData.BAR_1M),
            Path("tbank/moex/share/sber/bar_1m"),
            False,
        ),
        (
            MarketDataKey(
                DataProvider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
            ),
            Path("tbank/moex/share/sber/bar_1m/2025.parquet"),
            True,
        ),
    ],
)
def test_market_data_key_path_and_flags(
    key: MarketDataKey, expected_path: Path, is_file: bool
) -> None:
    assert key.path() == expected_path
    assert str(key) == str(expected_path)
    assert key.is_file is is_file
    assert key.is_dir is (not is_file)


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        (
            {
                "provider": DataProvider.TBANK,
                "md": MarketData.BAR_1M,
            },
            "without 'iid'",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "year": Year(2025),
            },
            "without 'md'",
        ),
    ],
)
def test_market_data_key_invalid_hierarchy(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(ValueError, match=error_msg):
        MarketDataKey(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        ({"provider": "tbank"}, "Expected DataProvider"),
        (
            {"provider": DataProvider.TBANK, "iid": "MOEX.SHARE.SBER"},
            "Expected InstrumentId",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "md": "bar_1m",
            },
            "Expected MarketData",
        ),
        (
            {
                "provider": DataProvider.TBANK,
                "iid": _IID,
                "md": MarketData.BAR_1M,
                "year": 2025,
            },
            "Expected Year",
        ),
    ],
)
def test_market_data_key_invalid_types(
    kwargs: dict[str, object], error_msg: str
) -> None:
    with pytest.raises(TypeError, match=error_msg):
        MarketDataKey(**kwargs)  # type: ignore[arg-type]
