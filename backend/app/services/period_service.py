from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.period_repository import PeriodRepository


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
