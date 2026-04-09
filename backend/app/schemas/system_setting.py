from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class SystemSettingRead(ORMModel):
    id: int
    key: str
    value: str
    updated_at: datetime


class SystemSettingUpsert(BaseModel):
    key: str = Field(min_length=1, max_length=120)
    value: str
