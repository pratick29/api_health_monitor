from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.routes.schemas import AnalyticsResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    total_checks = db.query(func.count(HealthCheck.id)).scalar() or 0
    successful_checks = (
        db.query(func.count(HealthCheck.id))
        .filter(HealthCheck.status_code == 200)
        .filter((HealthCheck.response_time.is_(None)) | (HealthCheck.response_time <= 2))
        .scalar()
        or 0
    )
    avg_response_time = db.query(func.avg(HealthCheck.response_time)).scalar()
    total_incidents = db.query(func.count(Incident.id)).scalar() or 0

    uptime = (successful_checks / total_checks * 100) if total_checks else 0
    avg_ms = f"{int(avg_response_time * 1000)}ms" if avg_response_time is not None else "0ms"

    return AnalyticsResponse(
        total_checks=total_checks,
        uptime_percentage=f"{uptime:.1f}%",
        average_response_time=avg_ms,
        total_incidents=total_incidents,
    )
