from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.endpoint import MonitoredAPI
from app.models.health_check import HealthCheck
from app.routes.schemas import APIStatusResponse

router = APIRouter(prefix="/status", tags=["Status"])


def _format_status(check: HealthCheck | None) -> tuple[str, str | None]:
    if not check:
        return "UNKNOWN", None
    if check.status_code == 200 and check.response_time is not None and check.response_time <= 2:
        return "UP", f"{int(check.response_time * 1000)}ms"
    return "DOWN", f"{int(check.response_time * 1000)}ms" if check.response_time is not None else None


@router.get("/", response_model=List[APIStatusResponse])
def get_status(db: Session = Depends(get_db)):
    apis = db.query(MonitoredAPI).order_by(MonitoredAPI.name).all()
    response = []
    for api in apis:
        latest = (
            db.query(HealthCheck)
            .filter(HealthCheck.api_id == api.id)
            .order_by(HealthCheck.timestamp.desc())
            .first()
        )
        state, response_time = _format_status(latest)
        response.append(
            APIStatusResponse(
                api_id=api.id,
                api=api.name,
                url=api.url,
                status=state,
                status_code=latest.status_code if latest else None,
                response_time=response_time,
                checked_at=latest.timestamp if latest else None,
            )
        )
    return response
