from sqlalchemy import select
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.course import Course
from app.models.course_session import CourseSession
from app.repositories.period_repository import PeriodRepository
from app.schemas.period_definition import PeriodDefinitionCreate


class PeriodService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PeriodRepository(db)

    def list(self):
        return self.repo.list()

    def update(self, period_number: int, start_time, end_time):
        entity = self.repo.get_by_number(period_number)
        if entity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Period not found")
        entity.start_time = start_time
        entity.end_time = end_time
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def create(self, payload: PeriodDefinitionCreate):
        if payload.period_number <= 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="period_number must be >= 1",
            )
        if self.repo.get_by_number(payload.period_number) is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Period already exists")
        return self.repo.create(payload)

    def delete(self, period_number: int):
        entity = self.repo.get_by_number(period_number)
        if entity is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Period not found")

        period_count = len(self.repo.list())
        if period_count <= 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="At least one period definition must remain",
            )

        in_use_course = self.db.scalar(
            select(Course).where(
                Course.period <= period_number,
                (Course.period + Course.period_count - 1) >= period_number,
            )
        )
        if in_use_course is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete period that is used by courses",
            )

        in_use_session = self.db.scalar(
            select(CourseSession).where(CourseSession.period_number == period_number)
        )
        if in_use_session is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete period that is used by sessions",
            )

        self.repo.delete(entity)
