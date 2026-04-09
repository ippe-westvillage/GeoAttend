from fastapi import APIRouter, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.security import basic_auth
from app.db.session import get_db
from app.services.map_service import MapService

router = APIRouter(prefix="/maps", tags=["maps"], dependencies=[Depends(basic_auth)])


@router.get("/course-sessions/{course_session_id}/folium", response_class=HTMLResponse)
def session_folium(course_session_id: int, db: Session = Depends(get_db)):
    service = MapService(db)
    return service.render_map_html(course_session_id)


@router.get("/course-sessions/{course_session_id}/data")
def session_map_data(course_session_id: int, db: Session = Depends(get_db)):
    service = MapService(db)
    return service.map_data(course_session_id)
