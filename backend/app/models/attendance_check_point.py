from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Text, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import PointStatus


class AttendanceCheckPoint(Base):
    __tablename__ = "attendance_check_points"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    attendance_judgement_id: Mapped[int] = mapped_column(
        ForeignKey("attendance_judgements.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location_check_id: Mapped[int] = mapped_column(
        ForeignKey("location_checks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    within_radius: Mapped[bool] = mapped_column(Boolean, nullable=False)
    point_status: Mapped[PointStatus] = mapped_column(SAEnum(PointStatus), nullable=False)
    reason_text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    attendance_judgement = relationship("AttendanceJudgement", back_populates="check_points")
    location_check = relationship("LocationCheck", back_populates="attendance_points")
