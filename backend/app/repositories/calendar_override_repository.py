from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.calendar_override import CalendarOverride
from app.schemas.calendar_override import CalendarOverrideCreate, CalendarOverrideUpdate


class CalendarOverrideRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[CalendarOverride]:
        stmt = select(CalendarOverride).order_by(CalendarOverride.target_date)
        return list(self.db.scalars(stmt).all())

    def get(self, override_id: int) -> CalendarOverride | None:
        return self.db.get(CalendarOverride, override_id)

    def get_by_date(self, target_date: date) -> CalendarOverride | None:
        stmt = select(CalendarOverride).where(CalendarOverride.target_date == target_date)
        return self.db.scalar(stmt)

    def create(self, payload: CalendarOverrideCreate) -> CalendarOverride:
        entity = CalendarOverride(**payload.model_dump())
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def update(self, entity: CalendarOverride, payload: CalendarOverrideUpdate) -> CalendarOverride:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, key, value)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity: CalendarOverride) -> None:
        self.db.delete(entity)
        self.db.commit()
