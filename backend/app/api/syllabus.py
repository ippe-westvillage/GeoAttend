from fastapi import APIRouter, Depends, Query

from app.core.extensions import EXTENSION_KYOTO_SU, require_extension
from app.core.security import basic_auth
from app.schemas.syllabus import SyllabusCourseRead, SyllabusFilterOptionsRead
from app.services.syllabus_service import SyllabusService

router = APIRouter(prefix="/syllabus", tags=["syllabus"], dependencies=[Depends(basic_auth)])


@router.get("/options", response_model=SyllabusFilterOptionsRead)
def get_syllabus_options(force_refresh: bool = False):
    require_extension(EXTENSION_KYOTO_SU)
    service = SyllabusService()
    return service.get_filter_options(force_refresh=force_refresh)


@router.get("/courses", response_model=list[SyllabusCourseRead])
def search_syllabus_courses(
    query: str = Query(default="", min_length=0, max_length=120),
    rishuu_nendo: str = Query(default="2026", min_length=4, max_length=4),
    kaikou_gakubu: str = Query(default=""),
    kaikouki: str = Query(default=""),
    haitou_nenji: str = Query(default=""),
    limit: int = Query(default=20, ge=1, le=100),
):
    require_extension(EXTENSION_KYOTO_SU)
    service = SyllabusService()
    return service.search_courses(
        query=query,
        rishuu_nendo=rishuu_nendo,
        kaikou_gakubu=kaikou_gakubu,
        kaikouki=kaikouki,
        haitou_nenji=haitou_nenji,
        limit=limit,
    )
