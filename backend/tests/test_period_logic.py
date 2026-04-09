from datetime import time

from app.utils.time_utils import is_within_time_window


def test_period_in_range():
    assert is_within_time_window(time(9, 30), time(9, 0), time(10, 30), buffer_minutes=0)


def test_period_with_buffer():
    assert is_within_time_window(time(8, 56), time(9, 0), time(10, 30), buffer_minutes=5)
    assert not is_within_time_window(time(8, 54), time(9, 0), time(10, 30), buffer_minutes=5)
