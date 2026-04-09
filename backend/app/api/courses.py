from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.models.enums import SemesterEnum
from app.schemas.common import Message
from app.schemas.course import CourseCreate, CourseRead, CourseUpdate
from app.services.course_service import CourseService

router = APIRouter(prefix="/courses", tags=["courses"], dependencies=[Depends(basic_auth)])


@router.get("", response_model=list[CourseRead])
def list_courses(
    semester: SemesterEnum | None = None,
    weekday: int | None = None,
    period: int | None = None,
    db: Session = Depends(get_db),
):
    service = CourseService(db)
    return service.list(semester=semester, weekday=weekday, period=period)


@router.post("", response_model=CourseRead, status_code=status.HTTP_201_CREATED)
def create_course(payload: CourseCreate, db: Session = Depends(get_db)):
    service = CourseService(db)
    return service.create(payload)


@router.get("/{course_id}", response_model=CourseRead)
def get_course(course_id: int, db: Session = Depends(get_db)):
    service = CourseService(db)
    return service.get_or_404(course_id)


@router.put("/{course_id}", response_model=CourseRead)
def update_course(course_id: int, payload: CourseUpdate, db: Session = Depends(get_db)):
    service = CourseService(db)
    return service.update(course_id, payload)


@router.delete("/{course_id}", response_model=Message)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    service = CourseService(db)
    service.delete(course_id)
    return Message(message="deleted")
