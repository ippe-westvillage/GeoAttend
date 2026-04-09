import json
from datetime import date, timedelta

from fastapi import HTTPException, status
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.constants import (
    CALENDAR_CLASS_TERMS_SETTING_KEY,
    CALENDAR_LONG_BREAKS_SETTING_KEY,
    CALENDAR_WEEK_START_SETTING_KEY,
)
from app.repositories.calendar_override_repository import CalendarOverrideRepository
from app.repositories.course_session_repository import CourseSessionRepository
from app.repositories.system_setting_repository import SystemSettingRepository
from app.schemas.calendar_config import (
    CalendarClassTerm,
    CalendarClosedDayRead,
    CalendarConfigRead,
    CalendarConfigUpdate,
    CalendarLongBreak,
)
from app.schemas.calendar_override import CalendarOverrideCreate, CalendarOverrideUpdate
from app.schemas.course_session import CourseSessionCreate, CourseSessionUpdate
from app.utils.japanese_holiday import get_japanese_national_holiday_name


class CalendarService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.override_repo = CalendarOverrideRepository(db)
        self.session_repo = CourseSessionRepository(db)
        self.setting_repo = SystemSettingRepository(db)

    def list_overrides(self):
        return self.override_repo.list()

    def create_override(self, payload: CalendarOverrideCreate):
        if self.override_repo.get_by_date(payload.target_date):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Override already exists")
        return self.override_repo.create(payload)

    def update_override(self, override_id: int, payload: CalendarOverrideUpdate):
        entity = self.override_repo.get(override_id)
        if not entity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Override not found")
        return self.override_repo.update(entity, payload)

    def delete_override(self, override_id: int) -> None:
        entity = self.override_repo.get(override_id)
        if not entity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Override not found")
        self.override_repo.delete(entity)

    def list_sessions(self, course_id=None, session_date=None):
        return self.session_repo.list(course_id=course_id, session_date=session_date)

    def create_session(self, payload: CourseSessionCreate):
        return self.session_repo.create(payload)

    def update_session(self, session_id: int, payload: CourseSessionUpdate):
        entity = self.session_repo.get(session_id)
        if not entity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course session not found")
        return self.session_repo.update(entity, payload)

    def delete_session(self, session_id: int) -> None:
        entity = self.session_repo.get(session_id)
        if not entity:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course session not found")
        self.session_repo.delete(entity)

    def get_config(self) -> CalendarConfigRead:
        week_start = self._load_week_start()
        long_breaks = self._load_long_breaks()
        class_terms = self._load_class_terms()
        return CalendarConfigRead(week_start=week_start, long_breaks=long_breaks, class_terms=class_terms)

    def update_config(self, payload: CalendarConfigUpdate) -> CalendarConfigRead:
        normalized_breaks = self._sort_long_breaks(payload.long_breaks)
        normalized_terms = self._sort_class_terms(payload.class_terms)
        self.setting_repo.upsert(CALENDAR_WEEK_START_SETTING_KEY, payload.week_start)
        serialized_breaks = json.dumps(
            [item.model_dump(mode="json") for item in normalized_breaks],
            ensure_ascii=False,
        )
        self.setting_repo.upsert(CALENDAR_LONG_BREAKS_SETTING_KEY, serialized_breaks)
        serialized_terms = json.dumps(
            [item.model_dump(mode="json") for item in normalized_terms],
            ensure_ascii=False,
        )
        self.setting_repo.upsert(CALENDAR_CLASS_TERMS_SETTING_KEY, serialized_terms)
        return CalendarConfigRead(
            week_start=payload.week_start,
            long_breaks=normalized_breaks,
            class_terms=normalized_terms,
        )

    def is_school_closed(self, target_date: date) -> bool:
        class_terms = self._load_class_terms()
        if self._is_out_of_class_term(target_date, class_terms):
            return True

        # Calendar override has the highest priority: when configured, classes can run
        # even on national holidays or long-break days.
        if self.override_repo.get_by_date(target_date):
            return False

        if get_japanese_national_holiday_name(target_date):
            return True
        for long_break in self._load_long_breaks():
            if long_break.start_date <= target_date <= long_break.end_date:
                return True
        return False

    def list_closed_days(self, start_date: date, end_date: date) -> list[CalendarClosedDayRead]:
        if start_date > end_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="start_date must be before or equal to end_date",
            )

        long_breaks = self._load_long_breaks()
        class_terms = self._load_class_terms()
        closed_days: list[CalendarClosedDayRead] = []
        cursor = start_date
        while cursor <= end_date:
            if self._is_out_of_class_term(cursor, class_terms):
                closed_days.append(
                    CalendarClosedDayRead(
                        target_date=cursor,
                        reason_type="out_of_term",
                        label="授業期間外",
                    )
                )

            holiday_name = get_japanese_national_holiday_name(cursor)
            if holiday_name:
                closed_days.append(
                    CalendarClosedDayRead(
                        target_date=cursor,
                        reason_type="national_holiday",
                        label=holiday_name,
                    )
                )

            for long_break in long_breaks:
                if long_break.start_date <= cursor <= long_break.end_date:
                    closed_days.append(
                        CalendarClosedDayRead(
                            target_date=cursor,
                            reason_type="long_break",
                            label=long_break.name,
                        )
                    )

            cursor += timedelta(days=1)

        closed_days.sort(key=lambda item: (item.target_date, item.reason_type, item.label))
        return closed_days

    def _load_week_start(self) -> str:
        value = self._get_setting(CALENDAR_WEEK_START_SETTING_KEY)
        if value in ("sunday", "monday"):
            return value
        return "sunday"

    def _load_long_breaks(self) -> list[CalendarLongBreak]:
        raw_value = self._get_setting(CALENDAR_LONG_BREAKS_SETTING_KEY)
        if not raw_value:
            return []
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, list):
            return []

        long_breaks: list[CalendarLongBreak] = []
        for item in parsed:
            try:
                long_breaks.append(CalendarLongBreak.model_validate(item))
            except ValidationError:
                continue
        return self._sort_long_breaks(long_breaks)

    def _load_class_terms(self) -> list[CalendarClassTerm]:
        raw_value = self._get_setting(CALENDAR_CLASS_TERMS_SETTING_KEY)
        if not raw_value:
            return []
        try:
            parsed = json.loads(raw_value)
        except json.JSONDecodeError:
            return []
        if not isinstance(parsed, list):
            return []

        class_terms: list[CalendarClassTerm] = []
        for item in parsed:
            try:
                class_terms.append(CalendarClassTerm.model_validate(item))
            except ValidationError:
                continue
        return self._sort_class_terms(class_terms)

    def _sort_long_breaks(self, long_breaks: list[CalendarLongBreak]) -> list[CalendarLongBreak]:
        return sorted(
            long_breaks,
            key=lambda item: (item.start_date, item.end_date, item.name),
        )

    def _sort_class_terms(self, class_terms: list[CalendarClassTerm]) -> list[CalendarClassTerm]:
        return sorted(
            class_terms,
            key=lambda item: (item.semester, item.start_date, item.end_date),
        )

    def _semester_for_date(self, target_date: date) -> str:
        return "spring" if 4 <= target_date.month <= 9 else "fall"

    def _is_out_of_class_term(
        self,
        target_date: date,
        class_terms: list[CalendarClassTerm] | None = None,
    ) -> bool:
        terms = class_terms if class_terms is not None else self._load_class_terms()
        semester = self._semester_for_date(target_date)
        scoped_terms = [term for term in terms if term.semester == semester]
        if not scoped_terms:
            return False
        return not any(term.start_date <= target_date <= term.end_date for term in scoped_terms)

    def _get_setting(self, key: str) -> str | None:
        setting = self.setting_repo.get_by_key(key)
        if setting is None:
            return None
        return setting.value
