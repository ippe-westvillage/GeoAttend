from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.extensions import EXTENSION_KYOTO_SU, require_extension
from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.campus_catalog import CampusCatalogRead
from app.schemas.classroom import (
    BuildingCoordinateRead,
    BuildingCoordinateUpdate,
    ClassroomCreate,
    ClassroomRead,
    ClassroomUpdate,
)
from app.schemas.common import Message
from app.services.classroom_service import ClassroomService

router = APIRouter(prefix="/classrooms", tags=["classrooms"], dependencies=[Depends(basic_auth)])


@router.get("/catalog", response_model=CampusCatalogRead)
def get_classroom_catalog(force_refresh: bool = False, db: Session = Depends(get_db)):
    require_extension(EXTENSION_KYOTO_SU)
    service = ClassroomService(db)
    return service.get_catalog(force_refresh=force_refresh)


@router.put("/buildings/{building_name}/coordinates", response_model=BuildingCoordinateRead)
def update_building_coordinate(
    building_name: str,
    payload: BuildingCoordinateUpdate,
    db: Session = Depends(get_db),
):
    require_extension(EXTENSION_KYOTO_SU)
    service = ClassroomService(db)
    return service.upsert_building_coordinate(building_name=building_name, payload=payload)


@router.delete("/buildings/{building_name}/coordinates", response_model=BuildingCoordinateRead)
def reset_building_coordinate(building_name: str, db: Session = Depends(get_db)):
    require_extension(EXTENSION_KYOTO_SU)
    service = ClassroomService(db)
    return service.reset_building_coordinate(building_name=building_name)


@router.get("", response_model=list[ClassroomRead])
def list_classrooms(db: Session = Depends(get_db)):
    service = ClassroomService(db)
    return service.list()


@router.post("", response_model=ClassroomRead, status_code=status.HTTP_201_CREATED)
def create_classroom(payload: ClassroomCreate, db: Session = Depends(get_db)):
    service = ClassroomService(db)
    return service.create(payload)


@router.get("/{classroom_id}", response_model=ClassroomRead)
def get_classroom(classroom_id: int, db: Session = Depends(get_db)):
    service = ClassroomService(db)
    return service.get_or_404(classroom_id)


@router.put("/{classroom_id}", response_model=ClassroomRead)
def update_classroom(classroom_id: int, payload: ClassroomUpdate, db: Session = Depends(get_db)):
    service = ClassroomService(db)
    return service.update(classroom_id, payload)


@router.delete("/{classroom_id}", response_model=Message)
def delete_classroom(classroom_id: int, db: Session = Depends(get_db)):
    service = ClassroomService(db)
    service.delete(classroom_id)
    return Message(message="deleted")
