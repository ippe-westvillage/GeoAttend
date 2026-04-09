from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app.models.building_coordinate_override import BuildingCoordinateOverride


class BuildingCoordinateOverrideRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_table(self) -> None:
        bind = self.db.get_bind()
        inspector = inspect(bind)
        if not inspector.has_table(BuildingCoordinateOverride.__tablename__):
            BuildingCoordinateOverride.__table__.create(bind=bind, checkfirst=True)

    def list(self) -> list[BuildingCoordinateOverride]:
        self.ensure_table()
        stmt = select(BuildingCoordinateOverride).order_by(BuildingCoordinateOverride.building_name)
        return list(self.db.scalars(stmt).all())

    def get_by_building_name(self, building_name: str) -> BuildingCoordinateOverride | None:
        self.ensure_table()
        stmt = select(BuildingCoordinateOverride).where(
            BuildingCoordinateOverride.building_name == building_name
        )
        return self.db.scalar(stmt)

    def upsert(self, building_name: str, latitude: float, longitude: float) -> BuildingCoordinateOverride:
        self.ensure_table()
        entity = self.get_by_building_name(building_name)
        if entity is None:
            entity = BuildingCoordinateOverride(
                building_name=building_name,
                latitude=latitude,
                longitude=longitude,
            )
            self.db.add(entity)
        else:
            entity.latitude = latitude
            entity.longitude = longitude
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, entity: BuildingCoordinateOverride) -> None:
        self.ensure_table()
        self.db.delete(entity)
        self.db.commit()
