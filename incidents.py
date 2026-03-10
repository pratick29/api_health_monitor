from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional

from app.core.database import get_db
from app.models.incident import Incident
from app.models.endpoint import Endpoint
from app.routes.schemas import IncidentResponse

router = APIRouter(prefix="/incidents", tags=["Incidents"])


def _to_response(incident: Incident) -> IncidentResponse:
    return IncidentResponse(
        id=incident.id,
        endpoint_id=incident.endpoint_id,
        endpoint_name=incident.endpoint.name,
        endpoint_url=incident.endpoint.url,
        incident_type=incident.incident_type,
        status_code=incident.status_code,
        response_time_ms=incident.response_time_ms,
        description=incident.description,
        occurred_at=incident.occurred_at,
    )


@router.get(
    "/",
    response_model=List[IncidentResponse],
    summary="List all incident logs (paginated)",
)
def list_incidents(
    endpoint_id: Optional[int] = Query(None, description="Filter by endpoint ID"),
    incident_type: Optional[str] = Query(None, description="Filter by incident type"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Incident)
        .options(joinedload(Incident.endpoint))
        .join(Endpoint, Incident.endpoint_id == Endpoint.id)
    )

    if endpoint_id is not None:
        query = query.filter(Incident.endpoint_id == endpoint_id)

    if incident_type:
        query = query.filter(Incident.incident_type == incident_type)

    incidents = query.order_by(Incident.occurred_at.desc()).offset(offset).limit(limit).all()
    return [_to_response(i) for i in incidents]


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
    summary="Get details of a specific incident",
)
def get_incident(incident_id: int, db: Session = Depends(get_db)):
    from fastapi import HTTPException

    incident = (
        db.query(Incident)
        .options(joinedload(Incident.endpoint))
        .filter(Incident.id == incident_id)
        .first()
    )
    if not incident:
        raise HTTPException(status_code=404, detail=f"Incident {incident_id} not found.")
    return _to_response(incident)
