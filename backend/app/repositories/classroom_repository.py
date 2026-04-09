from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.classroom import Classroom
from app.schemas.classroom import ClassroomCreate, ClassroomUpdate


class ClassroomRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[Classroom]:
        stmt = select(Classroom).order_by(Classroom.building_name, Classroom.room_name)
        return list(self.db.scalars(stmt).all())

    def get(self, classroom_id: int) -> Classroom | None:
        return self.db.get(Classroom, classroom_id)

    def get_by_building_and_room(self, building_name: str, room_name: str) -> Classroom | None:
        stmt = (
            select(Classroom)
            .where(Classroom.building_name == building_name, Classroom.room_name == room_name)
            .order_by(Classroom.id)
        )
        return self.db.scalar(stmt)

    def create(self, payload: ClassroomCreate) -> Classroom:
        entity = Classroom(**payload.model_dump())
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def update(self, entity: Classroom, payload: ClassroomUpdate) -> Classroom:
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(entity, key, value)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity: Classroom) -> None:
        self.db.delete(entity)
        self.db.commit()
