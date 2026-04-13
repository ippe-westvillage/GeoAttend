from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.attendance_judgement import AttendanceJudgement
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.location_check import LocationCheck
from app.utils.map_render import build_session_map_html


class MapService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()

    def _load_course_session(self, course_session_id: int) -> CourseSession:
        stmt = (
            select(CourseSession)
            .options(joinedload(CourseSession.course).joinedload(Course.classroom))
            .where(CourseSession.id == course_session_id)
        )
        session = self.db.scalar(stmt)
        if session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course session not found")
        return session

    def _load_checks(self, course_session_id: int) -> list[LocationCheck]:
        stmt = (
            select(LocationCheck)
            .where(LocationCheck.course_session_id == course_session_id)
            .order_by(LocationCheck.checked_at)
        )
        return list(self.db.scalars(stmt).all())

    def _load_judgement(self, course_session_id: int) -> AttendanceJudgement | None:
        stmt = select(AttendanceJudgement).where(AttendanceJudgement.course_session_id == course_session_id)
        return self.db.scalar(stmt)

    def render_map_html(self, course_session_id: int) -> str:
        course_session = self._load_course_session(course_session_id)
        checks = self._load_checks(course_session_id)
        judgement = self._load_judgement(course_session_id)

        return build_session_map_html(
            course_session=course_session,
            checks=checks,
            judgement=judgement,
            radius_m=float(self.settings.attendance_radius_m),
        )

    def map_data(self, course_session_id: int) -> dict:
        course_session = self._load_course_session(course_session_id)
        checks = self._load_checks(course_session_id)
        judgement = self._load_judgement(course_session_id)

        classroom = course_session.course.classroom
        return {
            "course_session_id": course_session.id,
            "course_name": course_session.course.course_name,
            "classroom": {
                "building_name": classroom.building_name if classroom else None,
                "room_name": classroom.room_name if classroom else None,
                "latitude": float(classroom.latitude) if classroom else None,
                "longitude": float(classroom.longitude) if classroom else None,
            },
            "radius_m": float(self.settings.attendance_radius_m),
            "points": [
                {
                    "id": check.id,
                    "checked_at": check.checked_at,
                    "latitude": check.latitude,
                    "longitude": check.longitude,
                    "status": check.source_status.value,
                    "accuracy": check.accuracy,
                }
                for check in checks
            ],
            "judgement": {
                "auto_status": judgement.auto_status.value if judgement else None,
                "final_status": judgement.final_status.value if judgement and judgement.final_status else None,
                "attend_status": judgement.attend_status.value if judgement else None,
                "reason_text": judgement.reason_text if judgement else None,
            },
        }
