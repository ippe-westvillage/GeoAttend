from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.location import LocationRead
from app.repositories.location_check_repository import LocationCheckRepository

router = APIRouter(prefix="/location-checks", tags=["location-checks"], dependencies=[Depends(basic_auth)])


@router.get("", response_model=list[LocationRead])
def list_location_checks(
    course_session_id: int | None = None,
    target_date: date | None = None,
    limit: int = 200,
    db: Session = Depends(get_db),
):
    repo = LocationCheckRepository(db)
    return repo.list(course_session_id=course_session_id, target_date=target_date, limit=limit)
