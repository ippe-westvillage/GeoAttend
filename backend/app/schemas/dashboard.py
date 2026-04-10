from datetime import datetime

from pydantic import BaseModel


class DashboardTodayClass(BaseModel):
    session_id: int | None = None
    course_id: int
    course_name: str
    period: int
    period_end: int
    start_time: str
    end_time: str
    classroom_name: str | None


class DashboardOverview(BaseModel):
    timestamp: datetime
    today_classes: list[DashboardTodayClass]
    current_status: str
    today_location_checks: int
    needs_review_count: int
    latest_gps_at: datetime | None
    system_state: str
