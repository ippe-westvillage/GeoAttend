from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class ClassroomBase(BaseModel):
    building_name: str = Field(min_length=1, max_length=120)
    room_name: str = Field(min_length=1, max_length=120)
    latitude: float
    longitude: float
    note: str | None = None


class ClassroomCreate(ClassroomBase):
    pass


class ClassroomUpdate(BaseModel):
    building_name: str | None = Field(default=None, min_length=1, max_length=120)
    room_name: str | None = Field(default=None, min_length=1, max_length=120)
    latitude: float | None = None
    longitude: float | None = None
    note: str | None = None


class ClassroomRead(ClassroomBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime


class BuildingCoordinateUpdate(BaseModel):
    latitude: float
    longitude: float


class BuildingCoordinateRead(BaseModel):
    building_name: str
    latitude: float
    longitude: float
    map_link_url: str
    is_overridden: bool
