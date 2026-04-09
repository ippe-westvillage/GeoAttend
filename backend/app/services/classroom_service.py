from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.building_coordinate_override_repository import (
    BuildingCoordinateOverrideRepository,
)
from app.repositories.classroom_repository import ClassroomRepository
from app.schemas.campus_catalog import BuildingCatalogItem, CampusCatalogRead
from app.schemas.classroom import (
    BuildingCoordinateRead,
    BuildingCoordinateUpdate,
    ClassroomCreate,
    ClassroomUpdate,
)
from app.services.campus_catalog_service import CampusCatalogService


class ClassroomService:
    def __init__(self, db: Session) -> None:
        self.repo = ClassroomRepository(db)
        self.override_repo = BuildingCoordinateOverrideRepository(db)
        self.catalog_service = CampusCatalogService()

    def list(self):
        return self.repo.list()

    def get_or_404(self, classroom_id: int):
        classroom = self.repo.get(classroom_id)
        if not classroom:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Classroom not found")
        return classroom

    def create(self, payload: ClassroomCreate):
        return self.repo.create(payload)

    def update(self, classroom_id: int, payload: ClassroomUpdate):
        classroom = self.get_or_404(classroom_id)
        return self.repo.update(classroom, payload)

    def delete(self, classroom_id: int) -> None:
        classroom = self.get_or_404(classroom_id)
        self.repo.delete(classroom)

    def get_catalog(self, force_refresh: bool = False) -> CampusCatalogRead:
        catalog = self.catalog_service.get_catalog(force_refresh=force_refresh)
        overrides = {
            item.building_name: item
            for item in self.override_repo.list()
        }
        merged_buildings: list[BuildingCatalogItem] = []
        for building in catalog.buildings:
            override = overrides.get(building.building_name)
            latitude = float(override.latitude) if override else building.latitude
            longitude = float(override.longitude) if override else building.longitude
            merged_buildings.append(
                BuildingCatalogItem(
                    building_name=building.building_name,
                    latitude=latitude,
                    longitude=longitude,
                    map_link_url=self._map_link(latitude=latitude, longitude=longitude),
                    is_overridden=override is not None,
                )
            )

        return CampusCatalogRead(
            source=catalog.source,
            fetched_at=catalog.fetched_at,
            buildings=merged_buildings,
            rooms_by_building=catalog.rooms_by_building,
        )

    def upsert_building_coordinate(
        self,
        building_name: str,
        payload: BuildingCoordinateUpdate,
    ) -> BuildingCoordinateRead:
        catalog = self.get_catalog(force_refresh=False)
        catalog_building = self._get_catalog_building_or_404(catalog, building_name)
        self.override_repo.upsert(
            building_name=catalog_building.building_name,
            latitude=payload.latitude,
            longitude=payload.longitude,
        )
        return BuildingCoordinateRead(
            building_name=catalog_building.building_name,
            latitude=payload.latitude,
            longitude=payload.longitude,
            map_link_url=self._map_link(latitude=payload.latitude, longitude=payload.longitude),
            is_overridden=True,
        )

    def reset_building_coordinate(self, building_name: str) -> BuildingCoordinateRead:
        catalog = self.get_catalog(force_refresh=False)
        catalog_building = self._get_catalog_building_or_404(catalog, building_name)

        existing = self.override_repo.get_by_building_name(catalog_building.building_name)
        if existing is not None:
            self.override_repo.delete(existing)

        base_catalog = self.catalog_service.get_catalog(force_refresh=False)
        base_building = self._get_catalog_building_or_404(base_catalog, building_name)
        return BuildingCoordinateRead(
            building_name=base_building.building_name,
            latitude=base_building.latitude,
            longitude=base_building.longitude,
            map_link_url=self._map_link(latitude=base_building.latitude, longitude=base_building.longitude),
            is_overridden=False,
        )

    @staticmethod
    def _map_link(latitude: float, longitude: float) -> str:
        return f"https://maps.google.co.jp/maps?q={latitude},{longitude}&ll={latitude},{longitude}&z=18"

    @staticmethod
    def _get_catalog_building_or_404(catalog: CampusCatalogRead, building_name: str) -> BuildingCatalogItem:
        for building in catalog.buildings:
            if building.building_name == building_name:
                return building

        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Building not found")
