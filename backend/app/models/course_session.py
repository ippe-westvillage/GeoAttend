from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.mixins import TimestampMixin


class CourseSession(TimestampMixin, Base):
    __tablename__ = "course_sessions"
    __table_args__ = (UniqueConstraint("course_id", "session_number", name="uq_course_session_number"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    session_number: Mapped[int] = mapped_column(Integer, nullable=False)
    session_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    period_number: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    is_ondemand: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_intensive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    intensive_group_code: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    course = relationship("Course", back_populates="course_sessions")
    location_checks = relationship("LocationCheck", back_populates="course_session")
    attendance_judgement = relationship(
        "AttendanceJudgement",
        back_populates="course_session",
        uselist=False,
        cascade="all, delete-orphan",
    )
