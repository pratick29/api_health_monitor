from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logging import logger
from app.models.endpoint import Endpoint
from app.services.monitoring import check_endpoint, persist_check_result
from app.routes.schemas import HealthCheckResponse, MessageResponse
from app.models.health_check import HealthCheck

router = APIRouter(prefix="/checks", tags=["Health Checks"])


@router.post(
    "/{endpoint_id}/run",
    response_model=HealthCheckResponse,
    summary="Manually trigger a health check for an endpoint right now",
)
def trigger_check(endpoint_id: int, db: Session = Depends(get_db)):
    ep = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not ep:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    result = check_endpoint(ep)
    persist_check_result(db, result)

    # Fetch the just-saved record
    latest = (
        db.query(HealthCheck)
        .filter(HealthCheck.endpoint_id == endpoint_id)
        .order_by(HealthCheck.checked_at.desc())
        .first()
    )
    logger.info(f"Manual check triggered for endpoint {endpoint_id} — healthy={result['is_healthy']}")
    return latest


@router.get(
    "/{endpoint_id}/history",
    response_model=list[HealthCheckResponse],
    summary="Get health check history for an endpoint",
)
def get_check_history(
    endpoint_id: int,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    ep = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not ep:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    checks = (
        db.query(HealthCheck)
        .filter(HealthCheck.endpoint_id == endpoint_id)
        .order_by(HealthCheck.checked_at.desc())
        .limit(max(1, min(limit, 500)))
        .all()
    )
    return checks
