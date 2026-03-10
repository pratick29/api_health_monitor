from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.services.monitoring import run_all_checks

settings = get_settings()

_scheduler: BackgroundScheduler | None = None


def _health_check_job():
    """Job executed by APScheduler — creates its own DB session."""
    db = SessionLocal()
    try:
        run_all_checks(db)
    except Exception as e:
        logger.error(f"Scheduler job error: {e}")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _health_check_job,
        trigger=IntervalTrigger(seconds=settings.CHECK_INTERVAL_SECONDS),
        id="health_check",
        name="Periodic API Health Check",
        replace_existing=True,
        misfire_grace_time=30,
    )
    _scheduler.start()
    logger.info(
        f"Scheduler started — health checks every {settings.CHECK_INTERVAL_SECONDS}s."
    )
    return _scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")


def get_scheduler() -> BackgroundScheduler | None:
    return _scheduler
