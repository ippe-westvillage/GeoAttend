from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.period_definition import PeriodDefinition


class PeriodRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[PeriodDefinition]:
        stmt = select(PeriodDefinition).order_by(PeriodDefinition.period_number)
        return list(self.db.scalars(stmt).all())

    def get_by_number(self, period_number: int) -> PeriodDefinition | None:
        stmt = select(PeriodDefinition).where(PeriodDefinition.period_number == period_number)
        return self.db.scalar(stmt)
