from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.period_definition import PeriodDefinition
from app.schemas.period_definition import PeriodDefinitionCreate


class PeriodRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[PeriodDefinition]:
        stmt = select(PeriodDefinition).order_by(PeriodDefinition.period_number)
        return list(self.db.scalars(stmt).all())

    def get_by_number(self, period_number: int) -> PeriodDefinition | None:
        stmt = select(PeriodDefinition).where(PeriodDefinition.period_number == period_number)
        return self.db.scalar(stmt)

    def create(self, payload: PeriodDefinitionCreate) -> PeriodDefinition:
        entity = PeriodDefinition(
            period_number=payload.period_number,
            start_time=payload.start_time,
            end_time=payload.end_time,
        )
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity: PeriodDefinition) -> None:
        self.db.delete(entity)
        self.db.commit()
