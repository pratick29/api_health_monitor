from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.endpoint import MonitoredAPI
from app.models.health_check import HealthCheck
from app.routes.schemas import HealthCheckResponse, MessageResponse
from app.services.monitoring import check_api, persist_check_result

router = APIRouter(prefix="/checks", tags=["Checks"])


@router.post("/trigger", response_model=MessageResponse)
def trigger_check(db: Session = Depends(get_db)):
    apis = db.query(MonitoredAPI).all()
    for api in apis:
        persist_check_result(db, check_api(api))
    return {"message": f"Triggered checks for {len(apis)} APIs."}


@router.get("/{api_id}", response_model=List[HealthCheckResponse])
def get_check_history(api_id: int, db: Session = Depends(get_db)):
    api = db.query(MonitoredAPI).filter(MonitoredAPI.id == api_id).first()
    if not api:
        raise HTTPException(status_code=404, detail="API not found.")

    return (
        db.query(HealthCheck)
        .filter(HealthCheck.api_id == api_id)
        .order_by(HealthCheck.timestamp.desc())
        .limit(20)
        .all()
    )
