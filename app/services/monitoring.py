import time
from datetime import datetime, timezone

import requests
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.models.endpoint import MonitoredAPI
from app.models.health_check import HealthCheck
from app.models.incident import Incident

settings = get_settings()


def check_api(api: MonitoredAPI) -> dict:
    started_at = time.monotonic()
    result = {
        "api_id": api.id,
        "status_code": None,
        "response_time": None,
        "message": None,
        "incident_type": None,
        "is_up": False,
    }

    try:
        response = requests.get(api.url, timeout=settings.RESPONSE_TIME_THRESHOLD_SECONDS + 3)
        elapsed = round(time.monotonic() - started_at, 3)
        result["status_code"] = response.status_code
        result["response_time"] = elapsed

        if response.status_code != 200:
            result["message"] = f"API returned status code {response.status_code}."
            result["incident_type"] = "bad_status"
        elif elapsed > settings.RESPONSE_TIME_THRESHOLD_SECONDS:
            result["message"] = (
                f"API response time {elapsed:.3f}s exceeded "
                f"{settings.RESPONSE_TIME_THRESHOLD_SECONDS:.3f}s."
            )
            result["incident_type"] = "slow_response"
        else:
            result["is_up"] = True
    except requests.RequestException as exc:
        elapsed = round(time.monotonic() - started_at, 3)
        result["response_time"] = elapsed
        result["message"] = f"Request failed: {str(exc)[:250]}"
        result["incident_type"] = "request_failed"

    return result


def persist_check_result(db: Session, result: dict) -> None:
    check = HealthCheck(
        api_id=result["api_id"],
        status_code=result["status_code"],
        response_time=result["response_time"],
        timestamp=datetime.now(timezone.utc),
    )
    db.add(check)

    if result["incident_type"]:
        incident = Incident(
            api_id=result["api_id"],
            status_code=result["status_code"],
            message=result["message"],
            response_time=result["response_time"],
            timestamp=datetime.now(timezone.utc),
            incident_type=result["incident_type"],
        )
        db.add(incident)

    db.commit()


def run_all_checks(db: Session) -> None:
    apis = db.query(MonitoredAPI).order_by(MonitoredAPI.id).all()
    if not apis:
        logger.info("No APIs registered for monitoring.")
        return

    logger.info("Running health checks for %s APIs.", len(apis))
    for api in apis:
        result = check_api(api)
        persist_check_result(db, result)
        logger.info(
            "Checked api_id=%s status_code=%s response_time=%s incident=%s",
            api.id,
            result["status_code"],
            result["response_time"],
            result["incident_type"],
        )
