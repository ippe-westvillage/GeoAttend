from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.attendance_check_point import AttendanceCheckPoint
from app.models.attendance_judgement import AttendanceJudgement
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, PointStatus
from app.models.location_check import LocationCheck
from app.repositories.attendance_repository import AttendanceRepository
from app.repositories.location_check_repository import LocationCheckRepository
from app.services.pyicloud_services import PyiCloudLocationService
from app.services.schedule_resolver_service import ScheduleResolverService
from app.utils.distance import haversine_distance_m
from app.utils.time_utils import now_in_tz, utcnow


class AttendanceService:
    def __init__(
        self,
        db: Session,
        location_service: PyiCloudLocationService | None = None,
    ) -> None:
        self.db = db
        self.settings = get_settings()
        self.location_service = location_service or PyiCloudLocationService()
        self.resolver = ScheduleResolverService(db)
        self.location_repo = LocationCheckRepository(db)
        self.attendance_repo = AttendanceRepository(db)

    @staticmethod
    def _is_manual_override(status_value: AttendanceStatus | None) -> bool:
        return status_value in (
            AttendanceStatus.MANUAL_OVERRIDE_PRESENT,
            AttendanceStatus.MANUAL_OVERRIDE_ABSENT,
            AttendanceStatus.MANUAL_OVERRIDE_ONDEMAND,
        )

    def _apply_auto_decision(
        self,
        judgement: AttendanceJudgement,
        status_value: AttendanceStatus,
        reason_text: str,
        nearest_distance_m: float | None,
    ) -> AttendanceJudgement:
        judgement.auto_status = status_value
        judgement.reason_text = reason_text
        judgement.nearest_distance_m = nearest_distance_m
        if not self._is_manual_override(judgement.final_status):
            judgement.final_status = status_value
        return self.attendance_repo.upsert_judgement(judgement)

    def run_periodic_check(self, now: datetime | None = None) -> list[AttendanceJudgement]:
        target_now = now or now_in_tz(self.settings.timezone)
        target_sessions = self.resolver.resolve_target_sessions(target_now)
        results: list[AttendanceJudgement] = []

        for course_session in target_sessions:
            judgement = self.process_course_session(course_session, target_now)
            results.append(judgement)

        return results

    def _get_or_create_judgement(self, course_session: CourseSession) -> AttendanceJudgement:
        existing = self.attendance_repo.get_judgement_by_course_session(course_session.id)
        if existing:
            return existing

        judgement = AttendanceJudgement(
            course_session_id=course_session.id,
            auto_status=AttendanceStatus.NEEDS_REVIEW,
            final_status=AttendanceStatus.NEEDS_REVIEW,
            nearest_distance_m=None,
            reason_text="No checks yet",
            decided_by=None,
            decided_at=None,
        )
        return self.attendance_repo.upsert_judgement(judgement)

    def _create_not_applicable_judgement(
        self,
        course_session: CourseSession,
        reason: str,
        status_value: AttendanceStatus,
    ) -> AttendanceJudgement:
        judgement = self._get_or_create_judgement(course_session)
        return self._apply_auto_decision(
            judgement=judgement,
            status_value=status_value,
            reason_text=reason,
            nearest_distance_m=None,
        )

    def process_course_session(
        self,
        course_session: CourseSession,
        checked_at: datetime | None = None,
    ) -> AttendanceJudgement:
        checked_time = checked_at or now_in_tz(self.settings.timezone)
        course = course_session.course

        if course.is_all_ondemand:
            return self._create_not_applicable_judgement(
                course_session,
                reason="Course configured as all ondemand",
                status_value=AttendanceStatus.ALL_ONDEMAND,
            )

        if course_session.is_ondemand:
            return self._create_not_applicable_judgement(
                course_session,
                reason="This session is configured as ondemand",
                status_value=AttendanceStatus.ONDEMAND,
            )

        if course.classroom is None:
            return self._create_not_applicable_judgement(
                course_session,
                reason="Classroom is not assigned",
                status_value=AttendanceStatus.NOT_APPLICABLE,
            )

        retry_result = self.location_service.get_current_location_with_retry(
            retry_count=self.settings.gps_retry_count
        )

        location_check = LocationCheck(
            course_session_id=course_session.id,
            checked_at=checked_time,
            latitude=retry_result.result.latitude,
            longitude=retry_result.result.longitude,
            accuracy=retry_result.result.accuracy,
            source_status=retry_result.result.status,
            retry_count=retry_result.retry_count,
            raw_payload_json=retry_result.result.raw_payload,
            created_at=utcnow(),
        )
        location_check = self.location_repo.create(location_check)

        judgement = self._get_or_create_judgement(course_session)

        distance_m: float | None = None
        within_radius = False
        point_status = PointStatus.GPS_FAILED
        reason_text = retry_result.result.error_message or retry_result.result.status.value

        if retry_result.result.is_success:
            classroom = course.classroom
            assert classroom is not None
            distance_m = haversine_distance_m(
                float(retry_result.result.latitude),
                float(retry_result.result.longitude),
                float(classroom.latitude),
                float(classroom.longitude),
            )
            within_radius = distance_m <= float(self.settings.attendance_radius_m)
            point_status = PointStatus.WITHIN_RADIUS if within_radius else PointStatus.OUTSIDE_RADIUS
            reason_text = (
                f"distance={distance_m:.2f}m"
                + (" within radius" if within_radius else " outside radius")
            )

        point = AttendanceCheckPoint(
            attendance_judgement_id=judgement.id,
            location_check_id=location_check.id,
            distance_m=distance_m,
            within_radius=within_radius,
            point_status=point_status,
            reason_text=reason_text,
            created_at=utcnow(),
        )
        self.attendance_repo.add_check_point(point)

        refreshed = self.attendance_repo.get_judgement_by_course_session(course_session.id)
        if refreshed is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to load judgement",
            )

        auto_status, auto_reason, nearest = self.derive_auto_status(course_session, refreshed)
        return self._apply_auto_decision(
            judgement=refreshed,
            status_value=auto_status,
            reason_text=auto_reason,
            nearest_distance_m=nearest,
        )

    def derive_auto_status(
        self,
        course_session: CourseSession,
        judgement: AttendanceJudgement,
    ) -> tuple[AttendanceStatus, str, float | None]:
        course = course_session.course

        if course.is_all_ondemand:
            return AttendanceStatus.ALL_ONDEMAND, "All sessions ondemand", None
        if course_session.is_ondemand:
            return AttendanceStatus.ONDEMAND, "Session marked as ondemand", None
        if course.classroom is None:
            return AttendanceStatus.NOT_APPLICABLE, "No classroom assigned", None

        points = judgement.check_points
        if not points:
            return AttendanceStatus.NEEDS_REVIEW, "No location points", None

        distances = [point.distance_m for point in points if point.distance_m is not None]
        nearest = min(distances) if distances else None

        valid_points = [
            point
            for point in points
            if point.point_status in (PointStatus.WITHIN_RADIUS, PointStatus.OUTSIDE_RADIUS)
        ]

        if any(point.within_radius for point in valid_points):
            return (
                AttendanceStatus.PRESENT,
                "At least one check point was within 50m",
                nearest,
            )

        if valid_points:
            return (
                AttendanceStatus.ABSENT,
                "All valid check points were outside 50m",
                nearest,
            )

        failed_points = [point for point in points if point.point_status == PointStatus.GPS_FAILED]
        if failed_points:
            return (
                AttendanceStatus.GPS_FAILED,
                "All check points failed to fetch GPS",
                None,
            )

        return AttendanceStatus.NEEDS_REVIEW, "Insufficient data", nearest

    def list_judgements(self, course_id=None, target_date=None):
        return self.attendance_repo.list_judgements(course_id=course_id, target_date=target_date)

    def finalize(
        self,
        judgement_id: int,
        attend_status: AttendanceStatus,
        operator_name: str,
        reason: str | None,
    ) -> AttendanceJudgement:
        judgement = self.db.get(AttendanceJudgement, judgement_id)
        if judgement is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Judgement not found")

        return self.attendance_repo.finalize(
            judgement=judgement,
            status=attend_status,
            operator=operator_name,
            reason=reason,
        )
