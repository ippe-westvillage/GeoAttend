from sqlalchemy.orm import Session

from app.repositories.system_setting_repository import SystemSettingRepository


class SystemSettingService:
    def __init__(self, db: Session) -> None:
        self.repo = SystemSettingRepository(db)

    def list(self):
        return self.repo.list()

    def upsert(self, key: str, value: str):
        return self.repo.upsert(key, value)
