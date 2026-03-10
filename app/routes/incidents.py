from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.incident import Incident
from app.routes.schemas import IncidentResponse

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("/", response_model=List[IncidentResponse])
def list_incidents(db: Session = Depends(get_db)):
    incidents = (
        db.query(Incident)
        .options(joinedload(Incident.api))
        .order_by(Incident.timestamp.desc())
        .all()
    )
    return [
        IncidentResponse(
            id=incident.id,
            api_id=incident.api_id,
            api_name=incident.api.name,
            status_code=incident.status_code,
            message=incident.message,
            response_time=incident.response_time,
            timestamp=incident.timestamp,
        )
        for incident in incidents
    ]
