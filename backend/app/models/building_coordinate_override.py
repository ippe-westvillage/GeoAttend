from sqlalchemy import Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import TimestampMixin


class BuildingCoordinateOverride(TimestampMixin, Base):
    __tablename__ = "building_coordinate_overrides"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    building_name: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    latitude: Mapped[float] = mapped_column(Numeric(10, 7), nullable=False)
    longitude: Mapped[float] = mapped_column(Numeric(10, 7), nullable=False)
