from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import SemesterEnum
from app.repositories.calendar_override_repository import CalendarOverrideRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.course_session_repository import CourseSessionRepository
from app.repositories.period_repository import PeriodRepository
from app.services.calendar_service import CalendarService
from app.schemas.course_session import CourseSessionCreate
from app.utils.time_utils import is_within_time_window


class ScheduleResolverService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.period_repo = PeriodRepository(db)
        self.course_repo = CourseRepository(db)
        self.course_session_repo = CourseSessionRepository(db)
        self.override_repo = CalendarOverrideRepository(db)
        self.calendar_service = CalendarService(db)

    def _current_semester(self, target_date: date) -> SemesterEnum:
        # 4-9月を春学期、10-3月を秋学期として扱う
        return SemesterEnum.SPRING if 4 <= target_date.month <= 9 else SemesterEnum.FALL

    def _active_period_numbers(self, now: datetime) -> list[int]:
        current = now.timetz().replace(tzinfo=None)
        period_numbers: list[int] = []
        for period in self.period_repo.list():
            if is_within_time_window(
                current=current,
                start=period.start_time,
                end=period.end_time,
                buffer_minutes=self.settings.period_buffer_minutes,
            ):
                period_numbers.append(period.period_number)
        return period_numbers

    def _applied_weekday(self, target_date: date) -> int:
        override = self.override_repo.get_by_date(target_date)
        if override:
            return override.applied_weekday
        return target_date.weekday()

    def _bind_or_create_session(self, course: Course, target_date: date) -> CourseSession | None:
        existing_by_date = self.course_session_repo.find_by_course_and_date(course.id, target_date)
        if existing_by_date:
            return existing_by_date

        unassigned = self.course_session_repo.find_first_unassigned(course.id)
        if unassigned:
            unassigned.session_date = target_date
            self.db.commit()
            self.db.refresh(unassigned)
            return unassigned

        next_number = self.course_session_repo.get_next_session_number(course.id)
        if next_number > course.total_sessions:
            return None

        return self.course_session_repo.create(
            CourseSessionCreate(
                course_id=course.id,
                session_number=next_number,
                session_date=target_date,
                is_ondemand=False,
                is_intensive=False,
                intensive_group_code=None,
                status_note=None,
            )
        )

    def resolve_target_sessions(self, now: datetime) -> list[CourseSession]:
        active_periods = self._active_period_numbers(now)
        if not active_periods:
            return []

        target_date = now.date()

        # Priority: date-specific sessions (intensive or exceptions)
        dated_stmt = (
            select(CourseSession)
            .join(CourseSession.course)
            .options(joinedload(CourseSession.course).joinedload(Course.classroom))
            .where(CourseSession.session_date == target_date, Course.period.in_(active_periods))
        )
        dated_sessions = list(self.db.scalars(dated_stmt).all())
        if dated_sessions:
            return dated_sessions

        if self.calendar_service.is_school_closed(target_date):
            return []

        applied_weekday = self._applied_weekday(target_date)
        semester = self._current_semester(target_date)

        courses = self.course_repo.list(
            semester=semester,
            weekday=applied_weekday,
        )

        target_courses = [course for course in courses if course.period in active_periods]
        resolved: list[CourseSession] = []
        for course in target_courses:
            session = self._bind_or_create_session(course, target_date)
            if session is not None:
                resolved.append(session)

        return resolved
