from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class CalendarOverrideBase(BaseModel):
    target_date: date
    actual_weekday: int = Field(ge=0, le=6)
    applied_weekday: int = Field(ge=0, le=6)
    note: str | None = None


class CalendarOverrideCreate(CalendarOverrideBase):
    pass


class CalendarOverrideUpdate(BaseModel):
    actual_weekday: int | None = Field(default=None, ge=0, le=6)
    applied_weekday: int | None = Field(default=None, ge=0, le=6)
    note: str | None = None


class CalendarOverrideRead(CalendarOverrideBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime
