from sqlalchemy import and_, select
from sqlalchemy.orm import Session, joinedload

from app.models.course import Course
from app.models.enums import SemesterEnum
from app.schemas.course import CourseCreate, CourseUpdate


class CourseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(
        self,
        semester: SemesterEnum | None = None,
        weekday: int | None = None,
        period: int | None = None,
    ) -> list[Course]:
        stmt = select(Course).options(joinedload(Course.classroom)).order_by(
            Course.semester, Course.weekday, Course.period, Course.id
        )
        conditions = []
        if semester is not None:
            conditions.append(Course.semester == semester)
        if weekday is not None:
            conditions.append(Course.weekday == weekday)
        if period is not None:
            conditions.append(
                and_(
                    Course.period <= period,
                    (Course.period + Course.period_count - 1) >= period,
                )
            )
        if conditions:
            stmt = stmt.where(and_(*conditions))
        return list(self.db.scalars(stmt).all())

    def get(self, course_id: int) -> Course | None:
        stmt = (
            select(Course)
            .options(joinedload(Course.classroom))
            .where(Course.id == course_id)
        )
        return self.db.scalar(stmt)

    def create(self, payload: CourseCreate) -> Course:
        entity = Course(
            **payload.model_dump(
                exclude={
                    "building_name",
                    "room_name",
                    "latitude",
                    "longitude",
                }
            )
        )
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return self.get(entity.id) or entity

    def update(self, entity: Course, payload: CourseUpdate) -> Course:
        for key, value in payload.model_dump(
            exclude_unset=True,
            exclude={
                "building_name",
                "room_name",
                "latitude",
                "longitude",
            },
        ).items():
            setattr(entity, key, value)
        self.db.commit()
        self.db.refresh(entity)
        return self.get(entity.id) or entity

    def delete(self, entity: Course) -> None:
        self.db.delete(entity)
        self.db.commit()

    def find_conflict(
        self,
        semester: SemesterEnum,
        weekday: int,
        period: int,
        period_count: int,
        excluding_id: int | None = None,
    ) -> Course | None:
        period_end = period + period_count - 1
        stmt = select(Course).where(
            Course.semester == semester,
            Course.weekday == weekday,
            Course.period <= period_end,
            (Course.period + Course.period_count - 1) >= period,
        )
        if excluding_id is not None:
            stmt = stmt.where(Course.id != excluding_id)
        return self.db.scalar(stmt)
