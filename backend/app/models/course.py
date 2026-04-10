from sqlalchemy import Boolean, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import SemesterEnum
from app.models.mixins import TimestampMixin


class Course(TimestampMixin, Base):
    __tablename__ = "courses"
    __table_args__ = (
        UniqueConstraint("semester", "weekday", "period", name="uq_course_semester_weekday_period"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    semester: Mapped[SemesterEnum] = mapped_column(Enum(SemesterEnum), nullable=False, index=True)
    weekday: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    period: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    period_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    classroom_id: Mapped[int | None] = mapped_column(ForeignKey("classrooms.id"), nullable=True)
    is_all_ondemand: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_auto_schedule_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    total_sessions: Mapped[int] = mapped_column(Integer, default=15, nullable=False)

    classroom = relationship("Classroom", back_populates="courses")
    course_sessions = relationship("CourseSession", back_populates="course", cascade="all, delete-orphan")
