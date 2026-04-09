from app.models.attendance_judgement import AttendanceJudgement
from app.models.audit_log import AuditLog
from app.models.classroom import Classroom
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import AttendanceStatus, SemesterEnum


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
