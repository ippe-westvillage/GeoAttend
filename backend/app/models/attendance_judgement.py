from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text, UniqueConstraint
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import AttendanceStatus
from app.models.mixins import TimestampMixin


class AttendanceJudgement(TimestampMixin, Base):
    __tablename__ = "attendance_judgements"
    __table_args__ = (UniqueConstraint("course_session_id", name="uq_attendance_course_session"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_session_id: Mapped[int] = mapped_column(
        ForeignKey("course_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    auto_status: Mapped[AttendanceStatus] = mapped_column(SAEnum(AttendanceStatus), nullable=False)
    final_status: Mapped[AttendanceStatus | None] = mapped_column(SAEnum(AttendanceStatus), nullable=True)
    nearest_distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    reason_text: Mapped[str] = mapped_column(Text, nullable=False)
    decided_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    course_session = relationship("CourseSession", back_populates="attendance_judgement")
    check_points = relationship(
        "AttendanceCheckPoint",
        back_populates="attendance_judgement",
        cascade="all, delete-orphan",
    )

    @property
    def attend_status(self) -> AttendanceStatus:
        return self.final_status or self.auto_status
