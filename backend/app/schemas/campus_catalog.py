from datetime import datetime

from pydantic import BaseModel, Field


class BuildingCatalogItem(BaseModel):
    building_name: str = Field(min_length=1, max_length=120)
    latitude: float
    longitude: float
    map_link_url: str
    is_overridden: bool = False


class CampusCatalogRead(BaseModel):
    source: str
    fetched_at: datetime
    buildings: list[BuildingCatalogItem]
    rooms_by_building: dict[str, list[str]]
