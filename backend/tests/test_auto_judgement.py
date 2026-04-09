from app.models.attendance_check_point import AttendanceCheckPoint
from app.models.attendance_judgement import AttendanceJudgement
from app.models.classroom import Classroom
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, PointStatus, SemesterEnum
from app.services.attendance_service import AttendanceService


def build_fixture():
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    course = Course(
        id=1,
        course_name="Course",
        semester=SemesterEnum.SPRING,
        weekday=0,
        period=1,
        classroom=classroom,
        is_all_ondemand=False,
        total_sessions=15,
    )
    session = CourseSession(id=1, course_id=1, session_number=1, course=course, is_ondemand=False, is_intensive=False)
    judgement = AttendanceJudgement(id=1, course_session_id=1, auto_status=AttendanceStatus.NEEDS_REVIEW, reason_text="")
    return session, judgement


def test_auto_status_present(db_session):
    session, judgement = build_fixture()
    judgement.check_points = [
        AttendanceCheckPoint(within_radius=False, point_status=PointStatus.OUTSIDE_RADIUS, reason_text="", location_check_id=1),
        AttendanceCheckPoint(within_radius=True, point_status=PointStatus.WITHIN_RADIUS, reason_text="", location_check_id=2),
    ]
    service = AttendanceService(db_session)
    status, _, _ = service.derive_auto_status(session, judgement)
    assert status == AttendanceStatus.PRESENT


def test_auto_status_absent(db_session):
    session, judgement = build_fixture()
    judgement.check_points = [
        AttendanceCheckPoint(within_radius=False, point_status=PointStatus.OUTSIDE_RADIUS, reason_text="", location_check_id=1),
    ]
    service = AttendanceService(db_session)
    status, _, _ = service.derive_auto_status(session, judgement)
    assert status == AttendanceStatus.ABSENT


def test_auto_status_gps_failed(db_session):
    session, judgement = build_fixture()
    judgement.check_points = [
        AttendanceCheckPoint(within_radius=False, point_status=PointStatus.GPS_FAILED, reason_text="", location_check_id=1),
    ]
    service = AttendanceService(db_session)
    status, _, _ = service.derive_auto_status(session, judgement)
    assert status == AttendanceStatus.GPS_FAILED
