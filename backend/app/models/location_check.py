from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, Text, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import LocationSourceStatus


class LocationCheck(Base):
    __tablename__ = "location_checks"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    course_session_id: Mapped[int | None] = mapped_column(
        ForeignKey("course_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    accuracy: Mapped[float | None] = mapped_column(Float, nullable=True)
    source_status: Mapped[LocationSourceStatus] = mapped_column(SAEnum(LocationSourceStatus), nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    raw_payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    course_session = relationship("CourseSession", back_populates="location_checks")
    attendance_points = relationship("AttendanceCheckPoint", back_populates="location_check")
