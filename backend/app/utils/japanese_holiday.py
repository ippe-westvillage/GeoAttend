from datetime import date, timedelta
from functools import lru_cache


def get_japanese_national_holiday_name(target_date: date) -> str | None:
    return _holidays_for_year(target_date.year).get(target_date)


@lru_cache(maxsize=256)
def _holidays_for_year(year: int) -> dict[date, str]:
    holidays: dict[date, str] = {}
    _add_fixed_and_movable_holidays(holidays, year)
    _add_substitute_holidays(holidays, year)
    _add_citizens_holidays(holidays, year)
    _add_substitute_holidays(holidays, year)
    return holidays


def _add_fixed_and_movable_holidays(holidays: dict[date, str], year: int) -> None:
    if year >= 1949:
        holidays[date(year, 1, 1)] = "元日"

    if year >= 2000:
        holidays[_nth_weekday_of_month(year, 1, weekday=0, nth=2)] = "成人の日"
    elif year >= 1949:
        holidays[date(year, 1, 15)] = "成人の日"

    if year >= 1967:
        holidays[date(year, 2, 11)] = "建国記念の日"

    if year >= 2020:
        holidays[date(year, 2, 23)] = "天皇誕生日"
    elif 1989 <= year <= 2018:
        holidays[date(year, 12, 23)] = "天皇誕生日"
    elif 1949 <= year <= 1988:
        holidays[date(year, 4, 29)] = "天皇誕生日"

    if year >= 1949:
        holidays[date(year, _vernal_equinox_month(), _vernal_equinox_day(year))] = "春分の日"

    if year >= 2007:
        holidays[date(year, 4, 29)] = "昭和の日"
    elif 1989 <= year <= 2006:
        holidays[date(year, 4, 29)] = "みどりの日"

    if year >= 1949:
        holidays[date(year, 5, 3)] = "憲法記念日"
        holidays[date(year, 5, 5)] = "こどもの日"

    if year >= 2007:
        holidays[date(year, 5, 4)] = "みどりの日"

    if year == 2020:
        holidays[date(year, 7, 23)] = "海の日"
    elif year == 2021:
        holidays[date(year, 7, 22)] = "海の日"
    elif year >= 2003:
        holidays[_nth_weekday_of_month(year, 7, weekday=0, nth=3)] = "海の日"
    elif year >= 1996:
        holidays[date(year, 7, 20)] = "海の日"

    if year == 2020:
        holidays[date(year, 8, 10)] = "山の日"
    elif year == 2021:
        holidays[date(year, 8, 8)] = "山の日"
    elif year >= 2016:
        holidays[date(year, 8, 11)] = "山の日"

    if year >= 2003:
        holidays[_nth_weekday_of_month(year, 9, weekday=0, nth=3)] = "敬老の日"
    elif year >= 1966:
        holidays[date(year, 9, 15)] = "敬老の日"

    if year >= 1948:
        holidays[date(year, _autumn_equinox_month(), _autumn_equinox_day(year))] = "秋分の日"

    if year == 2020:
        holidays[date(year, 7, 24)] = "スポーツの日"
    elif year == 2021:
        holidays[date(year, 7, 23)] = "スポーツの日"
    elif year >= 2022:
        holidays[_nth_weekday_of_month(year, 10, weekday=0, nth=2)] = "スポーツの日"
    elif year >= 2000:
        holidays[_nth_weekday_of_month(year, 10, weekday=0, nth=2)] = "体育の日"
    elif year >= 1966:
        holidays[date(year, 10, 10)] = "体育の日"

    if year >= 1948:
        holidays[date(year, 11, 3)] = "文化の日"
        holidays[date(year, 11, 23)] = "勤労感謝の日"

    # One-off modern national holidays
    if year == 2019:
        holidays[date(year, 5, 1)] = "天皇の即位の日"
        holidays[date(year, 10, 22)] = "即位礼正殿の儀"


def _add_substitute_holidays(holidays: dict[date, str], year: int) -> None:
    if year < 1973:
        return

    effective_from = date(1973, 4, 12)
    holiday_dates = sorted(holidays.keys())
    for holiday_date in holiday_dates:
        if holiday_date < effective_from:
            continue
        if holiday_date.weekday() != 6:
            continue

        substitute = holiday_date + timedelta(days=1)
        while substitute in holidays:
            substitute += timedelta(days=1)
        holidays.setdefault(substitute, "振替休日")


def _add_citizens_holidays(holidays: dict[date, str], year: int) -> None:
    if year < 1985:
        return

    day = date(year, 1, 2)
    end = date(year, 12, 30)
    while day <= end:
        if day not in holidays:
            previous_day = day - timedelta(days=1)
            next_day = day + timedelta(days=1)
            if previous_day in holidays and next_day in holidays:
                holidays[day] = "国民の休日"
        day += timedelta(days=1)


def _nth_weekday_of_month(year: int, month: int, weekday: int, nth: int) -> date:
    first = date(year, month, 1)
    first_delta = (weekday - first.weekday()) % 7
    return first + timedelta(days=first_delta + (nth - 1) * 7)


def _vernal_equinox_month() -> int:
    return 3


def _autumn_equinox_month() -> int:
    return 9


def _vernal_equinox_day(year: int) -> int:
    if year <= 1979:
        base = 20.8357
    elif year <= 2099:
        base = 20.8431
    else:
        base = 21.851
    return int(base + 0.242194 * (year - 1980) - (year - 1980) // 4)


def _autumn_equinox_day(year: int) -> int:
    if year <= 1979:
        base = 23.2588
    elif year <= 2099:
        base = 23.2488
    else:
        base = 24.2488
    return int(base + 0.242194 * (year - 1980) - (year - 1980) // 4)
