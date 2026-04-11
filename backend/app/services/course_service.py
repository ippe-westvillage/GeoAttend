from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.classroom_repository import ClassroomRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.period_repository import PeriodRepository
from app.schemas.classroom import ClassroomCreate, ClassroomUpdate
from app.schemas.course import CourseCreate, CourseUpdate


class CourseService:
    def __init__(self, db: Session) -> None:
        self.repo = CourseRepository(db)
        self.classroom_repo = ClassroomRepository(db)
        self.period_repo = PeriodRepository(db)

    def list(self, semester=None, weekday=None, period=None):
        return self.repo.list(semester=semester, weekday=weekday, period=period)

    def get_or_404(self, course_id: int):
        course = self.repo.get(course_id)
        if not course:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")
        return course

    def create(self, payload: CourseCreate):
        payload = self._resolve_classroom(payload)
        self._validate_period_range(payload.period, payload.period_count)
        conflict = self.repo.find_conflict(
            payload.semester,
            payload.weekday,
            payload.period,
            payload.period_count,
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Course conflict: same semester/weekday has overlapping period range",
            )
        try:
            return self.repo.create(payload)
        except IntegrityError as exc:
            raise HTTPException(status_code=400, detail=f"Failed to create course: {exc}") from exc

    def update(self, course_id: int, payload: CourseUpdate):
        course = self.get_or_404(course_id)
        payload = self._resolve_classroom(payload)
        next_semester = payload.semester if payload.semester is not None else course.semester
        next_weekday = payload.weekday if payload.weekday is not None else course.weekday
        next_period = payload.period if payload.period is not None else course.period
        next_period_count = payload.period_count if payload.period_count is not None else course.period_count
        self._validate_period_range(next_period, next_period_count)

        conflict = self.repo.find_conflict(
            next_semester,
            next_weekday,
            next_period,
            next_period_count,
            excluding_id=course.id,
        )
        if conflict:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Course conflict: same semester/weekday has overlapping period range",
            )

        return self.repo.update(course, payload)

    def delete(self, course_id: int) -> None:
        course = self.get_or_404(course_id)
        self.repo.delete(course)

    def _resolve_classroom(self, payload: CourseCreate | CourseUpdate):
        has_direct_classroom = any(
            value is not None
            for value in [payload.building_name, payload.room_name, payload.latitude, payload.longitude]
        )
        if not has_direct_classroom:
            return payload

        assert payload.building_name is not None
        assert payload.room_name is not None
        assert payload.latitude is not None
        assert payload.longitude is not None
        classroom_id = self._upsert_classroom(
            building_name=payload.building_name,
            room_name=payload.room_name,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
        return payload.model_copy(update={"classroom_id": classroom_id})

    def _upsert_classroom(
        self,
        building_name: str,
        room_name: str,
        latitude: float,
        longitude: float,
    ) -> int:
        classroom = self.classroom_repo.get_by_building_and_room(
            building_name=building_name,
            room_name=room_name,
        )
        if classroom is None:
            created = self.classroom_repo.create(
                ClassroomCreate(
                    building_name=building_name,
                    room_name=room_name,
                    latitude=latitude,
                    longitude=longitude,
                    note=None,
                )
            )
            return created.id

        if float(classroom.latitude) != latitude or float(classroom.longitude) != longitude:
            classroom = self.classroom_repo.update(
                classroom,
                ClassroomUpdate(latitude=latitude, longitude=longitude),
            )
        return classroom.id

    @staticmethod
    def _missing_period_numbers(
        available_periods: set[int],
        period: int,
        period_count: int,
    ) -> list[int]:
        period_end = period + period_count - 1
        return [period_number for period_number in range(period, period_end + 1) if period_number not in available_periods]

    def _validate_period_range(self, period: int, period_count: int) -> None:
        period_numbers = {item.period_number for item in self.period_repo.list()}
        if not period_numbers:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No period definitions exist. Configure periods first.",
            )

        missing = self._missing_period_numbers(period_numbers, period, period_count)
        if missing:
            missing_text = ", ".join(str(value) for value in missing)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Period definitions are missing for: {missing_text}",
            )
