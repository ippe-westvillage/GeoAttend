from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import DEFAULT_PERIOD_DEFINITIONS, DEFAULT_SYSTEM_SETTINGS
from app.models.period_definition import PeriodDefinition
from app.models.system_setting import SystemSetting


def seed_defaults(db: Session) -> None:
    for period_number, start_time, end_time in DEFAULT_PERIOD_DEFINITIONS:
        exists = db.scalar(
            select(PeriodDefinition).where(PeriodDefinition.period_number == period_number)
        )
        if not exists:
            db.add(
                PeriodDefinition(
                    period_number=period_number,
                    start_time=start_time,
                    end_time=end_time,
                )
            )

    for key, value in DEFAULT_SYSTEM_SETTINGS.items():
        exists = db.scalar(select(SystemSetting).where(SystemSetting.key == key))
        if not exists:
            db.add(SystemSetting(key=key, value=value))

    db.commit()
