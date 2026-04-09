from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.dashboard import DashboardOverview
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(basic_auth)])


@router.get("/overview", response_model=DashboardOverview)
def overview(db: Session = Depends(get_db)):
    service = DashboardService(db)
    return service.get_overview()
