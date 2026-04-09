from datetime import date

from app.utils.japanese_holiday import get_japanese_national_holiday_name


def test_showa_day_is_holiday():
    assert get_japanese_national_holiday_name(date(2026, 4, 29)) == "昭和の日"


def test_greenery_day_is_holiday():
    assert get_japanese_national_holiday_name(date(2026, 5, 4)) == "みどりの日"


def test_non_holiday_returns_none():
    assert get_japanese_national_holiday_name(date(2026, 4, 30)) is None


def test_substitute_holiday_is_detected():
    # 2021-08-08 山の日 (Sun) -> 2021-08-09 振替休日
    assert get_japanese_national_holiday_name(date(2021, 8, 9)) == "振替休日"
