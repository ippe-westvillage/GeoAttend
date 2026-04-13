from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import basic_auth
from app.db.session import get_db
from app.schemas.attendance import AttendanceJudgementRead, ManualFinalizeRequest
from app.services.attendance_service import AttendanceService

router = APIRouter(prefix="/attendance", tags=["attendance"], dependencies=[Depends(basic_auth)])


@router.get("/judgements", response_model=list[AttendanceJudgementRead])
def list_judgements(
    course_id: int | None = None,
    target_date: date | None = None,
    db: Session = Depends(get_db),
):
    service = AttendanceService(db)
    return service.list_judgements(course_id=course_id, target_date=target_date)


@router.post("/judgements/{judgement_id}/finalize", response_model=AttendanceJudgementRead)
def finalize_judgement(
    judgement_id: int,
    payload: ManualFinalizeRequest,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    service = AttendanceService(db)
    operator = payload.operator_name or settings.operator_name
    attend_status = payload.attend_status or payload.final_status
    if attend_status is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="attend_status is required",
        )
    return service.finalize(
        judgement_id=judgement_id,
        attend_status=attend_status,
        operator_name=operator,
        reason=payload.reason,
    )


@router.post("/run-check", response_model=list[AttendanceJudgementRead])
def run_check_now(db: Session = Depends(get_db)):
    service = AttendanceService(db)
    return service.run_periodic_check()
