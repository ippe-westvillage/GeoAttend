from datetime import date

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.calendar_config import (
    CalendarClosedDayRead,
    CalendarConfigRead,
    CalendarConfigUpdate,
)
from app.schemas.calendar_override import (
    CalendarOverrideCreate,
    CalendarOverrideRead,
    CalendarOverrideUpdate,
)
from app.schemas.common import Message
from app.schemas.course_session import CourseSessionCreate, CourseSessionRead, CourseSessionUpdate
from app.services.calendar_service import CalendarService

router = APIRouter(prefix="/calendar", tags=["calendar"], dependencies=[Depends(basic_auth)])


@router.get("/overrides", response_model=list[CalendarOverrideRead])
def list_overrides(db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.list_overrides()


@router.post("/overrides", response_model=CalendarOverrideRead, status_code=status.HTTP_201_CREATED)
def create_override(payload: CalendarOverrideCreate, db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.create_override(payload)


@router.put("/overrides/{override_id}", response_model=CalendarOverrideRead)
def update_override(
    override_id: int,
    payload: CalendarOverrideUpdate,
    db: Session = Depends(get_db),
):
    service = CalendarService(db)
    return service.update_override(override_id, payload)


@router.delete("/overrides/{override_id}", response_model=Message)
def delete_override(override_id: int, db: Session = Depends(get_db)):
    service = CalendarService(db)
    service.delete_override(override_id)
    return Message(message="deleted")


@router.get("/sessions", response_model=list[CourseSessionRead])
def list_sessions(
    course_id: int | None = None,
    session_date: date | None = None,
    db: Session = Depends(get_db),
):
    service = CalendarService(db)
    return service.list_sessions(course_id=course_id, session_date=session_date)


@router.post("/sessions", response_model=CourseSessionRead, status_code=status.HTTP_201_CREATED)
def create_session(payload: CourseSessionCreate, db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.create_session(payload)


@router.put("/sessions/{session_id}", response_model=CourseSessionRead)
def update_session(session_id: int, payload: CourseSessionUpdate, db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.update_session(session_id, payload)


@router.delete("/sessions/{session_id}", response_model=Message)
def delete_session(session_id: int, db: Session = Depends(get_db)):
    service = CalendarService(db)
    service.delete_session(session_id)
    return Message(message="deleted")


@router.get("/config", response_model=CalendarConfigRead)
def get_calendar_config(db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.get_config()


@router.put("/config", response_model=CalendarConfigRead)
def update_calendar_config(payload: CalendarConfigUpdate, db: Session = Depends(get_db)):
    service = CalendarService(db)
    return service.update_config(payload)


@router.get("/closed-days", response_model=list[CalendarClosedDayRead])
def list_closed_days(
    start_date: date,
    end_date: date,
    db: Session = Depends(get_db),
):
    service = CalendarService(db)
    return service.list_closed_days(start_date=start_date, end_date=end_date)
