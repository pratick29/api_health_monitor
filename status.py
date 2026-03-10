from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.models.endpoint import Endpoint
from app.models.health_check import HealthCheck
from app.routes.schemas import EndpointStatus

router = APIRouter(prefix="/status", tags=["Status"])


@router.get(
    "/",
    response_model=List[EndpointStatus],
    summary="Get the current health status of all monitored endpoints",
)
def get_all_statuses(db: Session = Depends(get_db)):
    endpoints = db.query(Endpoint).order_by(Endpoint.name).all()
    statuses = []

    for ep in endpoints:
        latest: HealthCheck | None = (
            db.query(HealthCheck)
            .filter(HealthCheck.endpoint_id == ep.id)
            .order_by(HealthCheck.checked_at.desc())
            .first()
        )

        statuses.append(
            EndpointStatus(
                endpoint_id=ep.id,
                endpoint_name=ep.name,
                url=ep.url,
                is_active=ep.is_active,
                last_checked_at=latest.checked_at if latest else None,
                last_status_code=latest.status_code if latest else None,
                last_response_time_ms=latest.response_time_ms if latest else None,
                is_healthy=latest.is_healthy if latest else None,
                error_message=latest.error_message if latest else None,
            )
        )

    return statuses


@router.get(
    "/{endpoint_id}",
    response_model=EndpointStatus,
    summary="Get the current health status of a single endpoint",
)
def get_endpoint_status(endpoint_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException

    ep = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not ep:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    latest: HealthCheck | None = (
        db.query(HealthCheck)
        .filter(HealthCheck.endpoint_id == ep.id)
        .order_by(HealthCheck.checked_at.desc())
        .first()
    )

    return EndpointStatus(
        endpoint_id=ep.id,
        endpoint_name=ep.name,
        url=ep.url,
        is_active=ep.is_active,
        last_checked_at=latest.checked_at if latest else None,
        last_status_code=latest.status_code if latest else None,
        last_response_time_ms=latest.response_time_ms if latest else None,
        is_healthy=latest.is_healthy if latest else None,
        error_message=latest.error_message if latest else None,
    )
