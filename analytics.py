from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from typing import Optional

from app.core.database import get_db
from app.models.endpoint import Endpoint
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.routes.schemas import AnalyticsSummary, EndpointAnalytics

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _build_endpoint_analytics(ep: Endpoint, db: Session) -> EndpointAnalytics:
    total_checks = db.query(func.count(HealthCheck.id)).filter(HealthCheck.endpoint_id == ep.id).scalar() or 0
    healthy_checks = (
        db.query(func.count(HealthCheck.id))
        .filter(HealthCheck.endpoint_id == ep.id, HealthCheck.is_healthy == True)  # noqa: E712
        .scalar()
        or 0
    )
    avg_rt = (
        db.query(func.avg(HealthCheck.response_time_ms))
        .filter(HealthCheck.endpoint_id == ep.id, HealthCheck.response_time_ms.isnot(None))
        .scalar()
    )
    min_rt = (
        db.query(func.min(HealthCheck.response_time_ms))
        .filter(HealthCheck.endpoint_id == ep.id, HealthCheck.response_time_ms.isnot(None))
        .scalar()
    )
    max_rt = (
        db.query(func.max(HealthCheck.response_time_ms))
        .filter(HealthCheck.endpoint_id == ep.id, HealthCheck.response_time_ms.isnot(None))
        .scalar()
    )
    total_incidents = (
        db.query(func.count(Incident.id)).filter(Incident.endpoint_id == ep.id).scalar() or 0
    )

    uptime_pct = (healthy_checks / total_checks * 100) if total_checks > 0 else 0.0

    return EndpointAnalytics(
        endpoint_id=ep.id,
        endpoint_name=ep.name,
        url=ep.url,
        total_checks=total_checks,
        healthy_checks=healthy_checks,
        uptime_percentage=round(uptime_pct, 2),
        avg_response_time_ms=round(avg_rt, 2) if avg_rt is not None else None,
        min_response_time_ms=round(min_rt, 2) if min_rt is not None else None,
        max_response_time_ms=round(max_rt, 2) if max_rt is not None else None,
        total_incidents=total_incidents,
    )


@router.get(
    "/",
    response_model=AnalyticsSummary,
    summary="Get analytics summary: uptime %, average response time, incident counts",
)
def get_analytics(
    active_only: bool = Query(False, description="Only include active endpoints"),
    db: Session = Depends(get_db),
):
    query = db.query(Endpoint)
    if active_only:
        query = query.filter(Endpoint.is_active == True)  # noqa: E712
    endpoints = query.order_by(Endpoint.name).all()

    endpoint_analytics = [_build_endpoint_analytics(ep, db) for ep in endpoints]

    total_checks = sum(e.total_checks for e in endpoint_analytics)
    total_healthy = sum(e.healthy_checks for e in endpoint_analytics)
    total_incidents = sum(e.total_incidents for e in endpoint_analytics)
    active_count = sum(1 for ep in endpoints if ep.is_active)
    overall_uptime = (total_healthy / total_checks * 100) if total_checks > 0 else 0.0

    return AnalyticsSummary(
        total_endpoints=len(endpoints),
        active_endpoints=active_count,
        overall_uptime_percentage=round(overall_uptime, 2),
        total_checks_performed=total_checks,
        total_incidents=total_incidents,
        endpoints=endpoint_analytics,
    )


@router.get(
    "/{endpoint_id}",
    response_model=EndpointAnalytics,
    summary="Get analytics for a specific endpoint",
)
def get_endpoint_analytics(endpoint_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException

    ep = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not ep:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    return _build_endpoint_analytics(ep, db)
