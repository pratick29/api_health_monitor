from datetime import datetime
from typing import Optional

from pydantic import BaseModel, HttpUrl, field_validator


class APICreate(BaseModel):
    name: str
    url: HttpUrl

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("name must not be empty")
        return value


class APIResponse(BaseModel):
    id: int
    name: str
    url: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HealthCheckResponse(BaseModel):
    id: int
    api_id: int
    status_code: Optional[int]
    response_time: Optional[float]
    timestamp: datetime

    model_config = {"from_attributes": True}


class IncidentResponse(BaseModel):
    id: int
    api_id: int
    api_name: str
    status_code: Optional[int]
    message: str
    response_time: Optional[float]
    timestamp: datetime


class APIStatusResponse(BaseModel):
    api_id: int
    api: str
    url: str
    status: str
    status_code: Optional[int]
    response_time: Optional[str]
    checked_at: Optional[datetime]


class AnalyticsResponse(BaseModel):
    total_checks: int
    uptime_percentage: str
    average_response_time: str
    total_incidents: int


class MessageResponse(BaseModel):
    message: str
