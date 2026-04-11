from datetime import time

from pydantic import BaseModel

from app.schemas.common import ORMModel


class PeriodDefinitionRead(ORMModel):
    id: int
    period_number: int
    start_time: time
    end_time: time


class PeriodDefinitionUpdate(BaseModel):
    start_time: time
    end_time: time


class PeriodDefinitionCreate(PeriodDefinitionUpdate):
    period_number: int
