# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from pathlib import Path

import pytest
from avin.domain.data.market_data import MarketData
from avin.domain.data.provider import Provider
from avin.domain.instrument.instrument_id import InstrumentId
from avin.domain.year import Year
from avin.storage.data_key import DataKey

_IID = InstrumentId.parse("MOEX.SHARE.SBER")


@pytest.mark.parametrize(
    ("key", "expected_path", "is_file"),
    [
        (
            DataKey(Provider.TBANK),
            Path("tbank"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _IID),
            Path("tbank/moex/share/sber"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _IID, MarketData.BAR_1M),
            Path("tbank/moex/share/sber/bar_1m"),
            False,
        ),
        (
            DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025)),
            Path("tbank/moex/share/sber/bar_1m/2025.parquet"),
            True,
        ),
    ],
)
def test_market_data_key_path_and_flags(
    key: DataKey, expected_path: Path, is_file: bool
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
                "provider": Provider.TBANK,
                "md": MarketData.BAR_1M,
            },
            "without 'iid'",
        ),
        (
            {
                "provider": Provider.TBANK,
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
        DataKey(**kwargs)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("kwargs", "error_msg"),
    [
        ({"provider": "tbank"}, "Expected Provider"),
        (
            {"provider": Provider.TBANK, "iid": "MOEX.SHARE.SBER"},
            "Expected InstrumentId",
        ),
        (
            {
                "provider": Provider.TBANK,
                "iid": _IID,
                "md": "bar_1m",
            },
            "Expected MarketData",
        ),
        (
            {
                "provider": Provider.TBANK,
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
        DataKey(**kwargs)  # type: ignore[arg-type]


def test_data_key_as_unpack_helpers() -> None:
    p_key = DataKey(Provider.TBANK)
    iid_key = DataKey(Provider.TBANK, _IID)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    file_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    assert iid_key.as_provider_iid() == (Provider.TBANK, _IID)
    assert md_key.as_provider_iid_md() == (
        Provider.TBANK,
        _IID,
        MarketData.BAR_1M,
    )
    assert file_key.as_provider_iid_md_year() == (
        Provider.TBANK,
        _IID,
        MarketData.BAR_1M,
        Year(2025),
    )

    with pytest.raises(ValueError, match="Expected instrument DataKey"):
        p_key.as_provider_iid()
    with pytest.raises(ValueError, match="Expected market data DataKey"):
        iid_key.as_provider_iid_md()
    with pytest.raises(ValueError, match="Expected file DataKey"):
        md_key.as_provider_iid_md_year()


def test_data_key_from_path_and_errors() -> None:
    rel = Path("tbank/moex/share/sber/bar_1m/2025.parquet")
    key = DataKey.from_path(rel)
    assert key == DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    with pytest.raises(TypeError, match="Expected Path"):
        DataKey.from_path("tbank/moex/share/sber/bar_1m/2025.parquet")  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="Expected relative path"):
        DataKey.from_path(Path("/tbank/moex/share/sber/bar_1m/2025.parquet"))

    with pytest.raises(ValueError, match="Invalid market data key path"):
        DataKey.from_path(Path("tbank/moex/share/sber/2025.parquet"))


def test_data_key_level_properties() -> None:
    p_key = DataKey(Provider.TBANK)
    iid_key = DataKey(Provider.TBANK, _IID)
    md_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    year_key = DataKey(Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025))

    assert p_key.is_provider is True
    assert p_key.is_instrument is False
    assert p_key.is_md is False
    assert p_key.is_year is False

    assert iid_key.is_provider is False
    assert iid_key.is_instrument is True
    assert iid_key.is_md is False
    assert iid_key.is_year is False

    assert md_key.is_provider is False
    assert md_key.is_instrument is False
    assert md_key.is_md is True
    assert md_key.is_year is False

    assert year_key.is_provider is False
    assert year_key.is_instrument is False
    assert year_key.is_md is False
    assert year_key.is_year is True


def test_data_key_add_operator_and_errors() -> None:
    p_key = DataKey(Provider.TBANK)
    iid_key = p_key + _IID
    md_key = iid_key + MarketData.BAR_1M
    year_key = md_key + Year(2025)

    assert iid_key == DataKey(Provider.TBANK, _IID)
    assert md_key == DataKey(Provider.TBANK, _IID, MarketData.BAR_1M)
    assert year_key == DataKey(
        Provider.TBANK, _IID, MarketData.BAR_1M, Year(2025)
    )

    with pytest.raises(ValueError, match="Cannot add InstrumentId"):
        _ = iid_key + _IID

    with pytest.raises(ValueError, match="Cannot add MarketData"):
        _ = p_key + MarketData.BAR_1M

    with pytest.raises(ValueError, match="Cannot add Year"):
        _ = iid_key + Year(2025)

    with pytest.raises(TypeError):
        _ = p_key + "bad"  # type: ignore[operator]
