from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo


def now_in_tz(timezone_name: str) -> datetime:
    return datetime.now(ZoneInfo(timezone_name))


def utcnow() -> datetime:
    return datetime.now(UTC)


def is_within_time_window(
    current: time,
    start: time,
    end: time,
    buffer_minutes: int = 0,
) -> bool:
    start_dt = datetime.combine(date.today(), start) - timedelta(minutes=buffer_minutes)
    end_dt = datetime.combine(date.today(), end) + timedelta(minutes=buffer_minutes)
    current_dt = datetime.combine(date.today(), current)
    return start_dt <= current_dt <= end_dt
