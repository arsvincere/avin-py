# ────────────────────────────────────────────────────────────────────────────
#  AVIN
#  Understand the market before trading it.
#
#  https://avin.info
# ────────────────────────────────────────────────────────────────────────────

from __future__ import annotations

from datetime import timedelta as TimeDelta

import pytest
from avin.domain.time import Time
from avin.domain.timeframe import TimeFrame


class TestTimeFrame:
    @pytest.mark.parametrize(
        ("tf", "expected_str", "expected_key"),
        [
            (TimeFrame.M1, "1M", "1m"),
            (TimeFrame.M5, "5M", "5m"),
            (TimeFrame.M10, "10M", "10m"),
            (TimeFrame.M15, "15M", "15m"),
            (TimeFrame.H1, "1H", "1h"),
            (TimeFrame.H4, "4H", "4h"),
            (TimeFrame.DAY, "D", "d"),
            (TimeFrame.WEEK, "W", "w"),
            (TimeFrame.MONTH, "M", "m"),
        ],
    )
    def test_str_and_key(
        self, tf: TimeFrame, expected_str: str, expected_key: str
    ) -> None:
        assert str(tf) == expected_str
        assert tf.key() == expected_key
        assert TimeFrame.from_key(expected_key) is tf

    def test_all_members_covered(self) -> None:
        assert len(TimeFrame) == 9

    @pytest.mark.parametrize(
        ("tf", "expected_seconds"),
        [
            (TimeFrame.M1, 60),
            (TimeFrame.M5, 300),
            (TimeFrame.M10, 600),
            (TimeFrame.M15, 900),
            (TimeFrame.H1, 3_600),
            (TimeFrame.H4, 14_400),
            (TimeFrame.DAY, 86_400),
            (TimeFrame.WEEK, 604_800),
        ],
    )
    def test_timedelta_seconds_and_nanos(
        self, tf: TimeFrame, expected_seconds: int
    ) -> None:
        assert tf.timedelta == TimeDelta(seconds=expected_seconds)
        assert tf.seconds == expected_seconds
        assert tf.nanos == expected_seconds * 1_000_000_000

    def test_month_fixed_duration_properties_raise_value_error(self) -> None:
        with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
            _ = TimeFrame.MONTH.timedelta

        with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
            _ = TimeFrame.MONTH.seconds

        with pytest.raises(ValueError, match="MONTH has no fixed timedelta"):
            _ = TimeFrame.MONTH.nanos

    @pytest.mark.parametrize(
        ("tf", "raw_time", "expected_begin", "expected_end"),
        [
            # Внутри минуты
            (
                TimeFrame.M1,
                "2026-01-01 12:34:45",
                "2026-01-01 12:34",
                "2026-01-01 12:35",
            ),
            # Точно на границе 5-минутки (должно относиться к новому фрейму)
            (
                TimeFrame.M5,
                "2026-01-01 12:35:00",
                "2026-01-01 12:35",
                "2026-01-01 12:40",
            ),
            # 10 и 15 минут
            (
                TimeFrame.M10,
                "2026-01-01 12:39:59",
                "2026-01-01 12:30",
                "2026-01-01 12:40",
            ),
            (
                TimeFrame.M15,
                "2026-01-01 12:44:00",
                "2026-01-01 12:30",
                "2026-01-01 12:45",
            ),
            # Часы и 4 часа
            (
                TimeFrame.H1,
                "2026-01-01 15:59:59",
                "2026-01-01 15:00",
                "2026-01-01 16:00",
            ),
            (
                TimeFrame.H4,
                "2026-01-01 07:12:00",
                "2026-01-01 04:00",
                "2026-01-01 08:00",
            ),
            # День
            (
                TimeFrame.DAY,
                "2026-01-01 23:59:59",
                "2026-01-01",
                "2026-01-02",
            ),
            # Неделя: 2026-11-22 — это воскресенье,
            # понедельник этой недели — 2026-11-16
            (
                TimeFrame.WEEK,
                "2026-11-22 13:05:00",
                "2026-11-16",
                "2026-11-23",
            ),
            # Неделя: ровно в понедельник 00:00
            (
                TimeFrame.WEEK,
                "2026-11-16 00:00:00",
                "2026-11-16",
                "2026-11-23",
            ),
            # Месяц: обычный месяц
            (
                TimeFrame.MONTH,
                "2026-05-18 14:20:00",
                "2026-05-01",
                "2026-06-01",
            ),
            # Месяц: високосный февраль 2024 (29 дней)
            (
                TimeFrame.MONTH,
                "2024-02-29 23:59:59",
                "2024-02-01",
                "2024-03-01",
            ),
            # Месяц: переход года (декабрь -> январь следующего года)
            (
                TimeFrame.MONTH,
                "2026-12-31 18:00:00",
                "2026-12-01",
                "2027-01-01",
            ),
        ],
    )
    def test_begin_and_end_frame(
        self,
        tf: TimeFrame,
        raw_time: str,
        expected_begin: str,
        expected_end: str,
    ) -> None:
        t = Time.from_str(raw_time)
        assert tf.begin_frame(t) == Time.from_str(expected_begin)
        assert tf.end_frame(t) == Time.from_str(expected_end)

    @pytest.mark.parametrize("tf", list(TimeFrame))
    def test_frame_contains_original_time(self, tf: TimeFrame) -> None:
        t = Time.from_str("2026-11-22 13:05:30")
        begin = tf.begin_frame(t)
        end = tf.end_frame(t)

        assert begin <= t < end

    @pytest.mark.parametrize(
        "invalid_time", [None, 1_000_000_000, "2026-01-01"]
    )
    def test_begin_and_end_frame_invalid_type_raises_type_error(
        self, invalid_time: object
    ) -> None:
        expected_type = type(invalid_time).__name__
        with pytest.raises(
            TypeError, match=f"Expected Time, got {expected_type}"
        ):
            TimeFrame.H1.begin_frame(invalid_time)  # type: ignore[arg-type]

        with pytest.raises(
            TypeError, match=f"Expected Time, got {expected_type}"
        ):
            TimeFrame.H1.end_frame(invalid_time)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("1m", TimeFrame.M1),
            ("1M", TimeFrame.M1),
            ("  4h \n\t ", TimeFrame.H4),
            ("d", TimeFrame.DAY),
            ("W", TimeFrame.WEEK),
            ("m", TimeFrame.MONTH),
            ("M", TimeFrame.MONTH),
        ],
    )
    def test_from_key_valid(self, raw: str, expected: TimeFrame) -> None:
        assert TimeFrame.from_key(raw) is expected

    @pytest.mark.parametrize(
        "invalid_key", ["", "   ", "2m", "1d", "1w", "1mo", "unknown"]
    )
    def test_from_key_unknown_raises_value_error(
        self, invalid_key: str
    ) -> None:
        with pytest.raises(
            ValueError, match=f"Unknown TimeFrame '{invalid_key}'"
        ):
            TimeFrame.from_key(invalid_key)

    @pytest.mark.parametrize("non_str", [None, 1, 60, TimeFrame.M1])
    def test_from_key_non_str_raises_type_error(
        self, non_str: object
    ) -> None:
        expected_type = type(non_str).__name__
        with pytest.raises(
            TypeError, match=f"Expected str, got {expected_type}"
        ):
            TimeFrame.from_key(non_str)  # type: ignore[arg-type]
