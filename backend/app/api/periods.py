from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.common import Message
from app.schemas.period_definition import (
    PeriodDefinitionCreate,
    PeriodDefinitionRead,
    PeriodDefinitionUpdate,
)
from app.services.period_service import PeriodService

router = APIRouter(prefix="/periods", tags=["periods"], dependencies=[Depends(basic_auth)])


@router.get("", response_model=list[PeriodDefinitionRead])
def list_periods(db: Session = Depends(get_db)):
    service = PeriodService(db)
    return service.list()


@router.put("/{period_number}", response_model=PeriodDefinitionRead)
def update_period(period_number: int, payload: PeriodDefinitionUpdate, db: Session = Depends(get_db)):
    service = PeriodService(db)
    return service.update(period_number=period_number, start_time=payload.start_time, end_time=payload.end_time)


@router.post("", response_model=PeriodDefinitionRead, status_code=status.HTTP_201_CREATED)
def create_period(payload: PeriodDefinitionCreate, db: Session = Depends(get_db)):
    service = PeriodService(db)
    return service.create(payload)


@router.delete("/{period_number}", response_model=Message)
def delete_period(period_number: int, db: Session = Depends(get_db)):
    service = PeriodService(db)
    service.delete(period_number)
    return Message(message="deleted")
