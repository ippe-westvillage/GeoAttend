import json
from datetime import date, datetime

from app.models.calendar_override import CalendarOverride
from app.models.classroom import Classroom
from app.models.course import Course
from app.models.course_session import CourseSession
from app.models.enums import SemesterEnum
from app.models.system_setting import SystemSetting
from app.services.schedule_resolver_service import ScheduleResolverService


def test_schedule_resolver_applies_calendar_override(db_session):
    classroom = Classroom(building_name="A", room_name="101", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Linear Algebra",
        semester=SemesterEnum.SPRING,
        weekday=0,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)

    target = date(2026, 4, 8)  # Wed
    db_session.add(
        CalendarOverride(
            target_date=target,
            actual_weekday=2,
            applied_weekday=0,
            note="Wed treated as Mon",
        )
    )
    db_session.commit()

    resolver = ScheduleResolverService(db_session)
    sessions = resolver.resolve_target_sessions(datetime(2026, 4, 8, 9, 20))
    assert len(sessions) == 1
    assert sessions[0].course_id == course.id


def test_schedule_resolver_prioritizes_dated_sessions(db_session):
    classroom = Classroom(building_name="B", room_name="201", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Intensive Seminar",
        semester=SemesterEnum.SPRING,
        weekday=3,
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    target = date(2026, 4, 9)
    db_session.add(
        CourseSession(
            course_id=course.id,
            session_number=7,
            session_date=target,
            is_ondemand=False,
            is_intensive=True,
            intensive_group_code="int-7",
        )
    )
    db_session.commit()

    resolver = ScheduleResolverService(db_session)
    sessions = resolver.resolve_target_sessions(datetime(2026, 4, 9, 9, 30))
    assert len(sessions) == 1
    assert sessions[0].session_number == 7


def test_schedule_resolver_skips_national_holiday_regular_courses(db_session):
    classroom = Classroom(building_name="C", room_name="301", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Physics",
        semester=SemesterEnum.SPRING,
        weekday=2,  # Wed
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.commit()

    # 2026-04-29 is 昭和の日
    resolver = ScheduleResolverService(db_session)
    sessions = resolver.resolve_target_sessions(datetime(2026, 4, 29, 9, 20))
    assert sessions == []


def test_schedule_resolver_allows_holiday_when_override_exists(db_session):
    classroom = Classroom(building_name="E", room_name="501", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Applied Math",
        semester=SemesterEnum.SPRING,
        weekday=0,  # Mon
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)

    # 2026-05-04 is みどりの日 (Mon)
    target = date(2026, 5, 4)
    db_session.add(
        CalendarOverride(
            target_date=target,
            actual_weekday=0,
            applied_weekday=0,
            note="Holiday but run regular Monday classes",
        )
    )
    db_session.commit()

    resolver = ScheduleResolverService(db_session)
    sessions = resolver.resolve_target_sessions(datetime(2026, 5, 4, 9, 20))
    assert len(sessions) == 1
    assert sessions[0].course_id == course.id


def test_schedule_resolver_skips_long_break_regular_courses(db_session):
    classroom = Classroom(building_name="D", room_name="401", latitude=35.0, longitude=135.0)
    db_session.add(classroom)
    db_session.flush()

    course = Course(
        course_name="Economics",
        semester=SemesterEnum.FALL,
        weekday=2,  # Wed
        period=1,
        classroom_id=classroom.id,
        is_all_ondemand=False,
        total_sessions=15,
    )
    db_session.add(course)
    db_session.flush()

    setting = db_session.query(SystemSetting).filter(SystemSetting.key == "calendar_long_breaks_json").one()
    setting.value = json.dumps(
        [
            {
                "name": "夏季休暇",
                "start_date": "2026-08-10",
                "end_date": "2026-08-20",
                "note": None,
            }
        ],
        ensure_ascii=False,
    )
    db_session.commit()

    resolver = ScheduleResolverService(db_session)
    sessions = resolver.resolve_target_sessions(datetime(2026, 8, 12, 9, 20))
    assert sessions == []
