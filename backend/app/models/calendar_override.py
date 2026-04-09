from datetime import date

from sqlalchemy import Date, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class CalendarOverride(TimestampMixin, Base):
    __tablename__ = "calendar_overrides"
    __table_args__ = (UniqueConstraint("target_date", name="uq_calendar_override_target_date"),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    target_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    actual_weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    applied_weekday: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
