from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ── Enums ──────────────────────────────────────────────────────────────────────

class HttpMethod(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    PATCH = "PATCH"
    DELETE = "DELETE"
    HEAD = "HEAD"
    OPTIONS = "OPTIONS"


class IncidentType(str, Enum):
    STATUS_CODE = "status_code"
    SLOW_RESPONSE = "slow_response"
    STATUS_CODE_AND_SLOW_RESPONSE = "status_code_and_slow_response"
    CONNECTION_ERROR = "connection_error"


# ── Endpoint schemas ───────────────────────────────────────────────────────────

class EndpointCreate(BaseModel):
    name: str
    url: HttpUrl
    method: HttpMethod = HttpMethod.GET
    description: Optional[str] = None

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name must not be empty")
        return v.strip()


class EndpointUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class EndpointResponse(BaseModel):
    id: int
    name: str
    url: str
    method: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── HealthCheck schemas ────────────────────────────────────────────────────────

class HealthCheckResponse(BaseModel):
    id: int
    endpoint_id: int
    status_code: Optional[int]
    response_time_ms: Optional[float]
    is_healthy: bool
    error_message: Optional[str]
    checked_at: datetime

    model_config = {"from_attributes": True}


# ── Current status schemas ─────────────────────────────────────────────────────

class EndpointStatus(BaseModel):
    endpoint_id: int
    endpoint_name: str
    url: str
    is_active: bool
    last_checked_at: Optional[datetime]
    last_status_code: Optional[int]
    last_response_time_ms: Optional[float]
    is_healthy: Optional[bool]
    error_message: Optional[str]


# ── Incident schemas ───────────────────────────────────────────────────────────

class IncidentResponse(BaseModel):
    id: int
    endpoint_id: int
    endpoint_name: str
    endpoint_url: str
    incident_type: str
    status_code: Optional[int]
    response_time_ms: Optional[float]
    description: str
    occurred_at: datetime

    model_config = {"from_attributes": True}


# ── Analytics schemas ──────────────────────────────────────────────────────────

class EndpointAnalytics(BaseModel):
    endpoint_id: int
    endpoint_name: str
    url: str
    total_checks: int
    healthy_checks: int
    uptime_percentage: float
    avg_response_time_ms: Optional[float]
    min_response_time_ms: Optional[float]
    max_response_time_ms: Optional[float]
    total_incidents: int


class AnalyticsSummary(BaseModel):
    total_endpoints: int
    active_endpoints: int
    overall_uptime_percentage: float
    total_checks_performed: int
    total_incidents: int
    endpoints: List[EndpointAnalytics]


# ── Generic response schemas ───────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list
