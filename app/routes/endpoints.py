from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.endpoint import MonitoredAPI
from app.routes.schemas import APICreate, APIResponse

router = APIRouter(prefix="/apis", tags=["APIs"])


@router.post("/", response_model=APIResponse, status_code=status.HTTP_201_CREATED)
def register_api(payload: APICreate, db: Session = Depends(get_db)):
    existing = db.query(MonitoredAPI).filter(MonitoredAPI.url == str(payload.url)).first()
    if existing:
        raise HTTPException(status_code=409, detail="API URL is already registered.")

    api = MonitoredAPI(name=payload.name, url=str(payload.url))
    db.add(api)
    db.commit()
    db.refresh(api)
    return api


@router.get("/", response_model=List[APIResponse])
def list_apis(db: Session = Depends(get_db)):
    return db.query(MonitoredAPI).order_by(MonitoredAPI.created_at.desc()).all()
