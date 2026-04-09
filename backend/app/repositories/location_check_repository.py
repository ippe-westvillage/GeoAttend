from datetime import UTC, date, datetime

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.models.location_check import LocationCheck


class LocationCheckRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, entity: LocationCheck) -> LocationCheck:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def list(
        self,
        course_session_id: int | None = None,
        target_date: date | None = None,
        limit: int = 200,
    ) -> list[LocationCheck]:
        stmt = select(LocationCheck).order_by(LocationCheck.checked_at.desc()).limit(limit)
        conditions = []
        if course_session_id is not None:
            conditions.append(LocationCheck.course_session_id == course_session_id)
        if target_date is not None:
            start_dt = datetime.combine(target_date, datetime.min.time(), tzinfo=UTC)
            end_dt = datetime.combine(target_date, datetime.max.time(), tzinfo=UTC)
            conditions.append(LocationCheck.checked_at >= start_dt)
            conditions.append(LocationCheck.checked_at <= end_dt)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return list(self.db.scalars(stmt).all())

    def latest_success(self) -> LocationCheck | None:
        stmt = (
            select(LocationCheck)
            .where(LocationCheck.latitude.is_not(None), LocationCheck.longitude.is_not(None))
            .order_by(LocationCheck.checked_at.desc())
            .limit(1)
        )
        return self.db.scalar(stmt)
