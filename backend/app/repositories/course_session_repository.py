from datetime import date

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.course_session import CourseSession
from app.schemas.course_session import CourseSessionCreate, CourseSessionUpdate


class CourseSessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        course_id: int | None = None,
        session_date: date | None = None,
    ) -> list[CourseSession]:
        stmt = select(CourseSession).options(joinedload(CourseSession.course)).order_by(
            CourseSession.session_date.nulls_last(),
            CourseSession.period_number.nulls_last(),
            CourseSession.session_number,
        )
        conditions = []
        if course_id is not None:
            conditions.append(CourseSession.course_id == course_id)
        if session_date is not None:
            conditions.append(CourseSession.session_date == session_date)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return list(self.db.scalars(stmt).all())

    def get(self, session_id: int) -> CourseSession | None:
        stmt = (
            select(CourseSession)
            .options(joinedload(CourseSession.course))
            .where(CourseSession.id == session_id)
        )
        return self.db.scalar(stmt)

    def create(self, payload: CourseSessionCreate) -> CourseSession:
        entity = CourseSession(**payload.model_dump())
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return self.get(entity.id) or entity

    def update(self, entity: CourseSession, payload: CourseSessionUpdate) -> CourseSession:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, key, value)
        self.db.commit()
        self.db.refresh(entity)
        return self.get(entity.id) or entity

    def delete(self, entity: CourseSession) -> None:
        self.db.delete(entity)
        self.db.commit()

    def find_by_course_and_date(self, course_id: int, target_date: date) -> CourseSession | None:
        stmt = select(CourseSession).where(
            CourseSession.course_id == course_id,
            CourseSession.session_date == target_date,
        )
        return self.db.scalar(stmt)

    def find_by_course_and_number(self, course_id: int, session_number: int) -> CourseSession | None:
        stmt = select(CourseSession).where(
            CourseSession.course_id == course_id,
            CourseSession.session_number == session_number,
        )
        return self.db.scalar(stmt)

    def get_next_session_number(self, course_id: int) -> int:
        stmt = select(func.coalesce(func.max(CourseSession.session_number), 0)).where(
            CourseSession.course_id == course_id
        )
        max_num = self.db.scalar(stmt) or 0
        return int(max_num) + 1

    def find_first_unassigned(self, course_id: int) -> CourseSession | None:
        stmt = (
            select(CourseSession)
            .where(CourseSession.course_id == course_id, CourseSession.session_date.is_(None))
            .order_by(CourseSession.session_number)
        )
        return self.db.scalar(stmt)
