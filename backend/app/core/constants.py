from datetime import time

DEFAULT_PERIOD_DEFINITIONS: list[tuple[int, time, time]] = [
    (1, time(hour=9, minute=0), time(hour=10, minute=30)),
    (2, time(hour=10, minute=45), time(hour=12, minute=15)),
    (3, time(hour=13, minute=15), time(hour=14, minute=45)),
    (4, time(hour=15, minute=0), time(hour=16, minute=30)),
    (5, time(hour=16, minute=45), time(hour=18, minute=15)),
]

DEFAULT_SYSTEM_SETTINGS: dict[str, str] = {
    "attendance_radius_m": "50",
    "gps_retry_count": "1",
    "gps_interval_minutes": "10",
    "log_retention_days": "60",
    "calendar_week_start": "sunday",
    "calendar_long_breaks_json": "[]",
    "calendar_class_terms_json": "[]",
}

CALENDAR_WEEK_START_SETTING_KEY = "calendar_week_start"
CALENDAR_LONG_BREAKS_SETTING_KEY = "calendar_long_breaks_json"
CALENDAR_CLASS_TERMS_SETTING_KEY = "calendar_class_terms_json"

SEMESTER_SPRING = "spring"
SEMESTER_FALL = "fall"

WEEKDAY_LABELS = {
    0: "Mon",
    1: "Tue",
    2: "Wed",
    3: "Thu",
    4: "Fri",
    5: "Sat",
    6: "Sun",
}
