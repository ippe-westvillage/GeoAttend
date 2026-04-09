from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class CalendarLongBreak(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    start_date: date
    end_date: date
    note: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def validate_range(self) -> "CalendarLongBreak":
        if self.start_date > self.end_date:
            raise ValueError("start_date must be before or equal to end_date")
        return self


class CalendarClassTerm(BaseModel):
    semester: Literal["spring", "fall"]
    start_date: date
    end_date: date
    note: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def validate_range(self) -> "CalendarClassTerm":
        if self.start_date > self.end_date:
            raise ValueError("start_date must be before or equal to end_date")
        return self


class CalendarConfigRead(BaseModel):
    week_start: Literal["sunday", "monday"] = "sunday"
    long_breaks: list[CalendarLongBreak] = Field(default_factory=list)
    class_terms: list[CalendarClassTerm] = Field(default_factory=list)


class CalendarConfigUpdate(BaseModel):
    week_start: Literal["sunday", "monday"] = "sunday"
    long_breaks: list[CalendarLongBreak] = Field(default_factory=list)
    class_terms: list[CalendarClassTerm] = Field(default_factory=list)


class CalendarClosedDayRead(BaseModel):
    target_date: date
    reason_type: Literal["national_holiday", "long_break", "out_of_term"]
    label: str
