from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from app.core.database import get_db
from app.core.logging import logger
from app.models.endpoint import Endpoint
from app.routes.schemas import (
    EndpointCreate,
    EndpointUpdate,
    EndpointResponse,
    MessageResponse,
)

router = APIRouter(prefix="/endpoints", tags=["Endpoints"])


@router.post(
    "/",
    response_model=EndpointResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new API endpoint to monitor",
)
def register_endpoint(payload: EndpointCreate, db: Session = Depends(get_db)):
    url_str = str(payload.url)

    existing = db.query(Endpoint).filter(Endpoint.url == url_str).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An endpoint with URL '{url_str}' is already registered.",
        )

    endpoint = Endpoint(
        name=payload.name,
        url=url_str,
        method=payload.method.value,
        description=payload.description,
    )
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)

    logger.info(f"Registered new endpoint: '{endpoint.name}' → {endpoint.url}")
    return endpoint


@router.get(
    "/",
    response_model=List[EndpointResponse],
    summary="List all monitored API endpoints",
)
def list_endpoints(
    active_only: bool = False,
    db: Session = Depends(get_db),
):
    query = db.query(Endpoint)
    if active_only:
        query = query.filter(Endpoint.is_active == True)  # noqa: E712
    return query.order_by(Endpoint.created_at.desc()).all()


@router.get(
    "/{endpoint_id}",
    response_model=EndpointResponse,
    summary="Get details of a specific endpoint",
)
def get_endpoint(endpoint_id: int, db: Session = Depends(get_db)):
    endpoint = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not endpoint:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")
    return endpoint


@router.patch(
    "/{endpoint_id}",
    response_model=EndpointResponse,
    summary="Update an endpoint (name, description, or active status)",
)
def update_endpoint(
    endpoint_id: int,
    payload: EndpointUpdate,
    db: Session = Depends(get_db),
):
    endpoint = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not endpoint:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(endpoint, field, value)

    endpoint.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(endpoint)

    logger.info(f"Updated endpoint {endpoint_id}: {update_data}")
    return endpoint


@router.delete(
    "/{endpoint_id}",
    response_model=MessageResponse,
    summary="Delete a monitored endpoint and all its history",
)
def delete_endpoint(endpoint_id: int, db: Session = Depends(get_db)):
    endpoint = db.query(Endpoint).filter(Endpoint.id == endpoint_id).first()
    if not endpoint:
        raise HTTPException(status_code=404, detail=f"Endpoint {endpoint_id} not found.")

    name = endpoint.name
    db.delete(endpoint)
    db.commit()

    logger.info(f"Deleted endpoint {endpoint_id} ('{name}').")
    return {"message": f"Endpoint '{name}' deleted successfully."}
