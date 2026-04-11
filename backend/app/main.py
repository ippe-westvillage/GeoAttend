from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    attendance,
    calendar,
    classrooms,
    courses,
    dashboard,
    extensions,
    health,
    location_checks,
    maps,
    meta,
    periods,
    pyicloud,
    syllabus,
    system_settings,
)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.init_db import seed_defaults
from app.db.session import SessionLocal
from app.jobs.scheduler import start_scheduler, stop_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()

    scheduler_enabled = settings.env != "test"
    if scheduler_enabled:
        start_scheduler()
    yield
    if scheduler_enabled:
        stop_scheduler()


settings = get_settings()
app = FastAPI(title="ClassAttendTrack API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api")
app.include_router(courses.router, prefix="/api")
app.include_router(classrooms.router, prefix="/api")
app.include_router(calendar.router, prefix="/api")
app.include_router(periods.router, prefix="/api")
app.include_router(attendance.router, prefix="/api")
app.include_router(location_checks.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(maps.router, prefix="/api")
app.include_router(system_settings.router, prefix="/api")
app.include_router(pyicloud.router, prefix="/api")
app.include_router(meta.router, prefix="/api")
app.include_router(syllabus.router, prefix="/api")
app.include_router(extensions.router, prefix="/api")
