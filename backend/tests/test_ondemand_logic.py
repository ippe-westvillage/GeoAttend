from app.models.classroom import Classroom
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, SemesterEnum
from app.services.attendance_service import AttendanceService


def test_all_ondemand_course_returns_all_ondemand(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Remote Lecture",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=2,
        classroom_id=classroom.id,
        is_all_ondemand=True,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.commit()

    session = db_session.get(CourseSession, session.id)
    service = AttendanceService(db_session)
    judgement = service.process_course_session(session)
    assert judgement.auto_status == AttendanceStatus.ALL_ONDEMAND


def test_single_ondemand_session_returns_ondemand(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Hybrid Lecture",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=2,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=3, session_date=None, is_ondemand=True, is_intensive=False)
    db_session.add(session)
    db_session.commit()

    session = db_session.get(CourseSession, session.id)
    service = AttendanceService(db_session)
    judgement = service.process_course_session(session)
    assert judgement.auto_status == AttendanceStatus.ONDEMAND
