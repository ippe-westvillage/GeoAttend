from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.models.enums import SemesterEnum
from app.schemas.classroom import ClassroomRead
from app.schemas.common import ORMModel


class CourseBase(BaseModel):
    course_name: str = Field(min_length=1, max_length=255)
    semester: SemesterEnum
    weekday: int = Field(ge=0, le=6)
    period: int = Field(ge=1, le=5)
    period_count: int = Field(default=1, ge=1, le=5)
    classroom_id: int | None = None
    is_all_ondemand: bool = False
    is_auto_schedule_enabled: bool = True
    total_sessions: int = Field(default=15, ge=1, le=60)

    @model_validator(mode="after")
    def validate_period_range(self) -> "CourseBase":
        period_end = self.period + self.period_count - 1
        if period_end > 5:
            raise ValueError("period + period_count - 1 must be <= 5")
        return self


class CourseCreate(CourseBase):
    building_name: str | None = Field(default=None, min_length=1, max_length=120)
    room_name: str | None = Field(default=None, min_length=1, max_length=120)
    latitude: float | None = None
    longitude: float | None = None

    @model_validator(mode="after")
    def validate_ondemand(self) -> "CourseCreate":
        if any(value is not None for value in [self.building_name, self.room_name, self.latitude, self.longitude]):
            if not self.building_name or not self.room_name:
                raise ValueError("building_name and room_name are required when direct classroom input is used")
            if self.latitude is None or self.longitude is None:
                raise ValueError("latitude and longitude are required when direct classroom input is used")
        return self


class CourseUpdate(BaseModel):
    course_name: str | None = Field(default=None, min_length=1, max_length=255)
    semester: SemesterEnum | None = None
    weekday: int | None = Field(default=None, ge=0, le=6)
    period: int | None = Field(default=None, ge=1, le=5)
    period_count: int | None = Field(default=None, ge=1, le=5)
    classroom_id: int | None = None
    building_name: str | None = Field(default=None, min_length=1, max_length=120)
    room_name: str | None = Field(default=None, min_length=1, max_length=120)
    latitude: float | None = None
    longitude: float | None = None
    is_all_ondemand: bool | None = None
    is_auto_schedule_enabled: bool | None = None
    total_sessions: int | None = Field(default=None, ge=1, le=60)

    @model_validator(mode="after")
    def validate_direct_classroom_input(self) -> "CourseUpdate":
        if any(value is not None for value in [self.building_name, self.room_name, self.latitude, self.longitude]):
            if not self.building_name or not self.room_name:
                raise ValueError("building_name and room_name are required when direct classroom input is used")
            if self.latitude is None or self.longitude is None:
                raise ValueError("latitude and longitude are required when direct classroom input is used")
        if self.period is not None and self.period_count is not None:
            period_end = self.period + self.period_count - 1
            if period_end > 5:
                raise ValueError("period + period_count - 1 must be <= 5")
        return self


class CourseRead(CourseBase, ORMModel):
    id: int
    created_at: datetime
    updated_at: datetime
    classroom: ClassroomRead | None = None
