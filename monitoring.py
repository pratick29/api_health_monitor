import time
import requests
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.models.endpoint import Endpoint
from app.models.health_check import HealthCheck
from app.models.incident import Incident

settings = get_settings()

TIMEOUT_SECONDS = settings.RESPONSE_TIME_THRESHOLD_SECONDS
THRESHOLD_MS = TIMEOUT_SECONDS * 1000  # convert to ms


def check_endpoint(endpoint: Endpoint) -> dict:
    """
    Perform a single HTTP health check on an endpoint.
    Returns a dict with check results.
    """
    result = {
        "endpoint_id": endpoint.id,
        "status_code": None,
        "response_time_ms": None,
        "is_healthy": False,
        "error_message": None,
        "incident_type": None,
        "incident_description": None,
    }

    try:
        start = time.monotonic()
        response = requests.request(
            method=endpoint.method,
            url=endpoint.url,
            timeout=TIMEOUT_SECONDS + 5,  # allow a bit beyond threshold before hard timeout
            allow_redirects=True,
        )
        elapsed_ms = (time.monotonic() - start) * 1000

        result["status_code"] = response.status_code
        result["response_time_ms"] = round(elapsed_ms, 2)

        # Evaluate health
        bad_status = response.status_code != 200
        slow_response = elapsed_ms > THRESHOLD_MS

        if bad_status and slow_response:
            result["incident_type"] = "status_code_and_slow_response"
            result["incident_description"] = (
                f"HTTP {response.status_code} returned and response took "
                f"{elapsed_ms:.0f}ms (threshold: {THRESHOLD_MS:.0f}ms)."
            )
        elif bad_status:
            result["incident_type"] = "status_code"
            result["incident_description"] = (
                f"Unexpected HTTP status code {response.status_code} (expected 200)."
            )
        elif slow_response:
            result["incident_type"] = "slow_response"
            result["incident_description"] = (
                f"Response time {elapsed_ms:.0f}ms exceeded threshold of {THRESHOLD_MS:.0f}ms."
            )
        else:
            result["is_healthy"] = True

    except requests.exceptions.Timeout:
        result["error_message"] = "Request timed out."
        result["incident_type"] = "connection_error"
        result["incident_description"] = f"Request to {endpoint.url} timed out after {TIMEOUT_SECONDS + 5}s."

    except requests.exceptions.ConnectionError as e:
        result["error_message"] = f"Connection error: {str(e)[:200]}"
        result["incident_type"] = "connection_error"
        result["incident_description"] = f"Could not connect to {endpoint.url}: {str(e)[:200]}"

    except Exception as e:
        result["error_message"] = f"Unexpected error: {str(e)[:200]}"
        result["incident_type"] = "connection_error"
        result["incident_description"] = f"Unexpected error while checking {endpoint.url}: {str(e)[:200]}"

    return result


def persist_check_result(db: Session, result: dict) -> None:
    """Save HealthCheck and optionally an Incident to the database."""
    health_check = HealthCheck(
        endpoint_id=result["endpoint_id"],
        status_code=result["status_code"],
        response_time_ms=result["response_time_ms"],
        is_healthy=result["is_healthy"],
        error_message=result["error_message"],
        checked_at=datetime.now(timezone.utc),
    )
    db.add(health_check)

    if result["incident_type"]:
        incident = Incident(
            endpoint_id=result["endpoint_id"],
            incident_type=result["incident_type"],
            status_code=result["status_code"],
            response_time_ms=result["response_time_ms"],
            description=result["incident_description"],
            occurred_at=datetime.now(timezone.utc),
        )
        db.add(incident)

    db.commit()


def run_all_checks(db: Session) -> None:
    """Fetch all active endpoints and run health checks for each."""
    endpoints = db.query(Endpoint).filter(Endpoint.is_active == True).all()  # noqa: E712

    if not endpoints:
        logger.debug("No active endpoints to check.")
        return

    logger.info(f"Running health checks for {len(endpoints)} endpoint(s)...")

    for endpoint in endpoints:
        try:
            result = check_endpoint(endpoint)
            persist_check_result(db, result)

            status_icon = "✓" if result["is_healthy"] else "✗"
            logger.info(
                f"{status_icon} [{endpoint.name}] {endpoint.url} — "
                f"status={result['status_code']} "
                f"time={result['response_time_ms']}ms "
                f"healthy={result['is_healthy']}"
            )
        except Exception as e:
            logger.error(f"Failed to check endpoint '{endpoint.name}' ({endpoint.url}): {e}")
