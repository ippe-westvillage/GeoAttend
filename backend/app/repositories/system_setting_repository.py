from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.system_setting import SystemSetting


class SystemSettingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list(self) -> list[SystemSetting]:
        stmt = select(SystemSetting).order_by(SystemSetting.key)
        return list(self.db.scalars(stmt).all())

    def get_by_key(self, key: str) -> SystemSetting | None:
        stmt = select(SystemSetting).where(SystemSetting.key == key)
        return self.db.scalar(stmt)

    def upsert(self, key: str, value: str) -> SystemSetting:
        entity = self.get_by_key(key)
        if entity is None:
            entity = SystemSetting(key=key, value=value)
            self.db.add(entity)
        else:
            entity.value = value
        self.db.commit()
        self.db.refresh(entity)
        return entity
