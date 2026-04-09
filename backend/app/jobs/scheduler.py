import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.attendance_service import AttendanceService

logger = logging.getLogger(__name__)
_scheduler: BackgroundScheduler | None = None


def periodic_attendance_check() -> None:
    db = SessionLocal()
    try:
        service = AttendanceService(db)
        results = service.run_periodic_check()
        logger.info("Periodic attendance check completed: %s sessions", len(results))
    except Exception:
        logger.exception("Periodic attendance check failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    settings = get_settings()
    scheduler = BackgroundScheduler(timezone=settings.timezone)
    scheduler.add_job(
        periodic_attendance_check,
        "interval",
        minutes=settings.gps_interval_minutes,
        id="attendance_periodic_check",
        replace_existing=True,
        max_instances=1,
        next_run_time=datetime.now(),
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info("Scheduler started with %s minute interval", settings.gps_interval_minutes)
    return scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
