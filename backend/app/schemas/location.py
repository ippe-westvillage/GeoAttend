from datetime import datetime

from pydantic import BaseModel

from app.models.enums import LocationSourceStatus
from app.schemas.common import ORMModel


class LocationRead(ORMModel):
    id: int
    course_session_id: int | None
    checked_at: datetime
    latitude: float | None
    longitude: float | None
    accuracy: float | None
    source_status: LocationSourceStatus
    retry_count: int
    raw_payload_json: dict | None
    created_at: datetime


class LocationSnapshot(BaseModel):
    latitude: float
    longitude: float
    accuracy: float | None = None
    raw_payload: dict | None = None
