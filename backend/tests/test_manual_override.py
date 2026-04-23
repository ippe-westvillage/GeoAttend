from app.models.attendance_judgement import AttendanceJudgement
from app.models.audit_log import AuditLog
from app.models.classroom import Classroom
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, SemesterEnum
from app.services.attendance_service import AttendanceService


def test_manual_finalize_creates_audit_log(client, db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Networks",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.flush()

    judgement = AttendanceJudgement(
        course_session_id=session.id,
        auto_status=AttendanceStatus.GPS_FAILED,
        final_status=None,
        reason_text="gps failed",
    )
    db_session.add(judgement)
    db_session.commit()

    response = client.post(
        f"/api/attendance/judgements/{judgement.id}/finalize",
        json={"final_status": "manual_override_present", "reason": "teacher confirmed"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["final_status"] == "manual_override_present"

    logs = db_session.query(AuditLog).all()
    assert len(logs) == 1
    assert logs[0].action == "manual_finalize"


def test_manual_finalize_accepts_ondemand_override(client, db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Networks",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.flush()

    judgement = AttendanceJudgement(
        course_session_id=session.id,
        auto_status=AttendanceStatus.ABSENT,
        final_status=None,
        reason_text="outside radius",
    )
    db_session.add(judgement)
    db_session.commit()

    response = client.post(
        f"/api/attendance/judgements/{judgement.id}/finalize",
        json={"final_status": "manual_override_ondemand", "reason": "watched archive"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["final_status"] == "manual_override_ondemand"
    assert payload["attend_status"] == "manual_override_ondemand"


def test_attend_defaults_to_auto_status_when_no_manual_override(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Security",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=True,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.commit()

    service = AttendanceService(db_session)
    judgement = service.process_course_session(session)
    assert judgement.auto_status == AttendanceStatus.ALL_ONDEMAND
    assert judgement.final_status == AttendanceStatus.ALL_ONDEMAND
    assert judgement.attend_status == AttendanceStatus.ALL_ONDEMAND


def test_manual_override_is_preserved_when_auto_status_changes(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Security",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=True,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.flush()

    judgement = AttendanceJudgement(
        course_session_id=session.id,
        auto_status=AttendanceStatus.GPS_FAILED,
        final_status=AttendanceStatus.MANUAL_OVERRIDE_ABSENT,
        reason_text="manually corrected",
    )
    db_session.add(judgement)
    db_session.commit()

    service = AttendanceService(db_session)
    updated = service.process_course_session(session)
    assert updated.auto_status == AttendanceStatus.ALL_ONDEMAND
    assert updated.final_status == AttendanceStatus.MANUAL_OVERRIDE_ABSENT
    assert updated.attend_status == AttendanceStatus.MANUAL_OVERRIDE_ABSENT


def test_manual_ondemand_override_is_preserved_when_auto_status_changes(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Security",
        semester=SemesterEnum.SPRING,
        weekday=1,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=True,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    session = CourseSession(course_id=course.id, session_number=1, session_date=None, is_ondemand=False, is_intensive=False)
    db_session.add(session)
    db_session.flush()

    judgement = AttendanceJudgement(
        course_session_id=session.id,
        auto_status=AttendanceStatus.GPS_FAILED,
        final_status=AttendanceStatus.MANUAL_OVERRIDE_ONDEMAND,
        reason_text="watched archive",
    )
    db_session.add(judgement)
    db_session.commit()

    service = AttendanceService(db_session)
    updated = service.process_course_session(session)
    assert updated.auto_status == AttendanceStatus.ALL_ONDEMAND
    assert updated.final_status == AttendanceStatus.MANUAL_OVERRIDE_ONDEMAND
    assert updated.attend_status == AttendanceStatus.MANUAL_OVERRIDE_ONDEMAND
