from fastapi import APIRouter, Depends

from app.core.constants import WEEKDAY_LABELS
from app.core.security import basic_auth

router = APIRouter(prefix="/meta", tags=["meta"], dependencies=[Depends(basic_auth)])


@router.get("/semesters")
def semesters():
    return [{"value": "spring", "label": "Spring"}, {"value": "fall", "label": "Fall"}]


@router.get("/weekdays")
def weekdays():
    return [{"value": idx, "label": label} for idx, label in WEEKDAY_LABELS.items() if idx <= 5]
