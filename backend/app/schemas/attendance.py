from datetime import datetime

from pydantic import BaseModel

from app.models.enums import AttendanceStatus, PointStatus
from app.schemas.common import ORMModel
from app.schemas.course_session import CourseSessionRead


class AttendanceCheckPointRead(ORMModel):
    id: int
    attendance_judgement_id: int
    location_check_id: int
    distance_m: float | None
    within_radius: bool
    point_status: PointStatus
    reason_text: str
    created_at: datetime


class AttendanceJudgementRead(ORMModel):
    id: int
    course_session_id: int
    auto_status: AttendanceStatus
    final_status: AttendanceStatus | None
    attend_status: AttendanceStatus
    nearest_distance_m: float | None
    reason_text: str
    decided_by: str | None
    decided_at: datetime | None
    created_at: datetime
    updated_at: datetime
    course_session: CourseSessionRead | None = None
    check_points: list[AttendanceCheckPointRead] = []


class ManualFinalizeRequest(BaseModel):
    attend_status: AttendanceStatus | None = None
    final_status: AttendanceStatus | None = None
    operator_name: str | None = None
    reason: str | None = None


class AttendanceSummary(BaseModel):
    total: int
    present_like: int
    absent_like: int
    needs_review: int
