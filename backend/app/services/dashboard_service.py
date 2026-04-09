from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.course import Course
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
        stmt = (
            select(Course)
            .where(Course.semester == semester, Course.weekday == applied_weekday)
            .order_by(Course.period)
        )
        courses = list(self.db.scalars(stmt).all())
        periods = {period.period_number: period for period in self.period_repo.list()}

        items: list[DashboardTodayClass] = []
        for course in courses:
            period = periods.get(course.period)
            items.append(
                DashboardTodayClass(
                    course_id=course.id,
                    course_name=course.course_name,
                    period=course.period,
                    start_time=period.start_time.strftime("%H:%M") if period else "--:--",
                    end_time=period.end_time.strftime("%H:%M") if period else "--:--",
                    classroom_name=(
                        f"{course.classroom.building_name} {course.classroom.room_name}"
                        if course.classroom
                        else None
                    ),
                )
            )
        return items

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
