from pydantic import BaseModel, Field


class SyllabusOption(BaseModel):
    value: str
    label: str


class SyllabusFilterOptionsRead(BaseModel):
    rishuu_nendo_options: list[SyllabusOption]
    kaikou_gakubu_options: list[SyllabusOption]
    kaikouki_options: list[SyllabusOption]
    haitou_nenji_options: list[SyllabusOption]


class SyllabusCourseRead(BaseModel):
    opening_term: str = Field(default="")
    weekday_period: str = Field(default="")
    faculty: str = Field(default="")
    course_name: str = Field(default="")
    assigned_year: str = Field(default="")
    instructors: list[str] = Field(default_factory=list)
    syllabus_url: str | None = None
