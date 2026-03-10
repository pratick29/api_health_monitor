from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.services.monitoring import run_all_checks

settings = get_settings()
_scheduler: BackgroundScheduler | None = None


def _health_check_job() -> None:
    db = SessionLocal()
    try:
        run_all_checks(db)
    except Exception:
        logger.exception("Scheduled health check job failed.")
    finally:
        db.close()


def start_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        return _scheduler

    _scheduler = BackgroundScheduler(timezone="UTC")
    _scheduler.add_job(
        _health_check_job,
        IntervalTrigger(seconds=settings.CHECK_INTERVAL_SECONDS),
        id="api-health-check",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started with %s second interval.", settings.CHECK_INTERVAL_SECONDS)
    return _scheduler


def stop_scheduler():
    global _scheduler
    if _scheduler and _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")
