from datetime import time

from sqlalchemy import Time
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PeriodDefinition(Base):
    __tablename__ = "period_definitions"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    period_number: Mapped[int] = mapped_column(unique=True, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
