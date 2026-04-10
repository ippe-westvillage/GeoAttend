from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, SemesterEnum
from app.models.location_check import LocationCheck
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.calendar_override_repository import CalendarOverrideRepository
from app.repositories.location_check_repository import LocationCheckRepository
from app.repositories.period_repository import PeriodRepository
from app.schemas.dashboard import DashboardOverview, DashboardTodayClass
from app.services.pyicloud_services import PyiCloudAuthService
from app.services.schedule_resolver_service import ScheduleResolverService
from app.utils.time_utils import now_in_tz


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = get_settings()
        self.period_repo = PeriodRepository(db)
        self.override_repo = CalendarOverrideRepository(db)
        self.location_repo = LocationCheckRepository(db)
        self.attendance_repo = AttendanceRepository(db)
        self.schedule_resolver = ScheduleResolverService(db)
        self.auth_service = PyiCloudAuthService()

    def _semester_for_date(self, target_date) -> SemesterEnum:
        return SemesterEnum.SPRING if 4 <= target_date.month <= 9 else SemesterEnum.FALL

    def _today_classes(self, now_dt: datetime) -> list[DashboardTodayClass]:
        target_date = now_dt.date()
        applied_weekday = target_date.weekday()
        override = self.override_repo.get_by_date(target_date)
        if override:
            applied_weekday = override.applied_weekday

        semester = self._semester_for_date(target_date)
        regular_stmt = (
            select(Course)
            .where(
                Course.semester == semester,
                Course.weekday == applied_weekday,
                Course.is_auto_schedule_enabled.is_(True),
            )
            .order_by(Course.period)
        )
        regular_courses = list(self.db.scalars(regular_stmt).all())

        dated_stmt = (
            select(CourseSession)
            .join(CourseSession.course)
            .options(joinedload(CourseSession.course).joinedload(Course.classroom))
            .where(CourseSession.session_date == target_date)
            .order_by(CourseSession.period_number.nulls_last(), CourseSession.session_number, Course.id)
        )
        dated_sessions = list(self.db.scalars(dated_stmt).all())

        periods = {period.period_number: period for period in self.period_repo.list()}

        items_by_key: dict[str, DashboardTodayClass] = {}
        for course in regular_courses:
            period_start = periods.get(course.period)
            period_end_number = course.period + course.period_count - 1
            period_end = periods.get(period_end_number)
            items_by_key[f"course-{course.id}"] = DashboardTodayClass(
                session_id=None,
                course_id=course.id,
                course_name=course.course_name,
                period=course.period,
                period_end=period_end_number,
                start_time=period_start.start_time.strftime("%H:%M") if period_start else "--:--",
                end_time=period_end.end_time.strftime("%H:%M") if period_end else "--:--",
                classroom_name=(
                    f"{course.classroom.building_name} {course.classroom.room_name}"
                    if course.classroom
                    else None
                ),
            )

        # Date-specific sessions take priority over weekly auto rows for the same course.
        for session in dated_sessions:
            course = session.course
            if course is None:
                continue

            items_by_key.pop(f"course-{course.id}", None)
            start_period_number = session.period_number if session.period_number is not None else course.period
            if session.period_number is None:
                period_end_number = course.period + course.period_count - 1
            else:
                period_end_number = session.period_number

            period_start = periods.get(start_period_number)
            period_end = periods.get(period_end_number)
            items_by_key[f"session-{session.id}"] = DashboardTodayClass(
                session_id=session.id,
                course_id=course.id,
                course_name=course.course_name,
                period=start_period_number,
                period_end=period_end_number,
                start_time=period_start.start_time.strftime("%H:%M") if period_start else "--:--",
                end_time=period_end.end_time.strftime("%H:%M") if period_end else "--:--",
                classroom_name=(
                    f"{course.classroom.building_name} {course.classroom.room_name}"
                    if course.classroom
                    else None
                ),
            )

        return sorted(
            items_by_key.values(),
            key=lambda item: (item.period, item.period_end, item.course_id, item.session_id or 0),
        )

    def get_overview(self) -> DashboardOverview:
        now_dt = now_in_tz(self.settings.timezone)
        today_classes = self._today_classes(now_dt)
        active_sessions = self.schedule_resolver.resolve_target_sessions(now_dt)

        if active_sessions:
            active_names = ", ".join(
                [session.course.course_name for session in active_sessions if session.course is not None]
            )
            current_status = f"in_class: {active_names}"
        else:
            current_status = "idle"

        today_checks = self.location_repo.list(target_date=now_dt.date(), limit=5000)
        latest_gps = self.location_repo.latest_success()

        judgements = self.attendance_repo.list_judgements(target_date=now_dt.date())
        needs_review_count = len(
            [
                judgement
                for judgement in judgements
                if judgement.final_status is None
                and judgement.auto_status in (AttendanceStatus.GPS_FAILED, AttendanceStatus.NEEDS_REVIEW)
            ]
        )

        auth_state = self.auth_service.get_status()
        system_state = "ready" if auth_state.get("authenticated") or auth_state["provider"] == "mock" else "attention"

        return DashboardOverview(
            timestamp=now_dt,
            today_classes=today_classes,
            current_status=current_status,
            today_location_checks=len(today_checks),
            needs_review_count=needs_review_count,
            latest_gps_at=latest_gps.checked_at if latest_gps else None,
            system_state=system_state,
        )
