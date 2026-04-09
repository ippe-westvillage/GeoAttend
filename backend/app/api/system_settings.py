from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.system_setting import SystemSettingRead, SystemSettingUpsert
from app.services.system_setting_service import SystemSettingService

router = APIRouter(prefix="/system-settings", tags=["system-settings"], dependencies=[Depends(basic_auth)])


@router.get("", response_model=list[SystemSettingRead])
def list_settings(db: Session = Depends(get_db)):
    service = SystemSettingService(db)
    return service.list()


@router.put("", response_model=SystemSettingRead)
def upsert_setting(payload: SystemSettingUpsert, db: Session = Depends(get_db)):
    service = SystemSettingService(db)
    return service.upsert(payload.key, payload.value)
