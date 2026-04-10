from datetime import date, datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class CourseSessionBase(BaseModel):
    course_id: int
    session_number: int = Field(ge=1, le=60)
    session_date: date | None = None
    period_number: int | None = Field(default=None, ge=1, le=5)
    is_ondemand: bool = False
    is_intensive: bool = False
    intensive_group_code: str | None = None
    status_note: str | None = None


class CourseSessionCreate(CourseSessionBase):
    pass


class CourseSessionUpdate(BaseModel):
    session_date: date | None = None
    period_number: int | None = Field(default=None, ge=1, le=5)
    is_ondemand: bool | None = None
    is_intensive: bool | None = None
    intensive_group_code: str | None = None
    status_note: str | None = None


class CourseSessionRead(CourseSessionBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime
