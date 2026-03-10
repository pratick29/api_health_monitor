from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base


class HealthCheck(Base):
    __tablename__ = "health_checks"

    id = Column(Integer, primary_key=True, index=True)
    endpoint_id = Column(Integer, ForeignKey("endpoints.id", ondelete="CASCADE"), nullable=False, index=True)
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Float, nullable=True)  # milliseconds
    is_healthy = Column(Boolean, nullable=False)
    error_message = Column(String(1024), nullable=True)
    checked_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    endpoint = relationship("Endpoint", back_populates="health_checks")

    def __repr__(self):
        return (
            f"<HealthCheck(id={self.id}, endpoint_id={self.endpoint_id}, "
            f"is_healthy={self.is_healthy}, status_code={self.status_code})>"
        )
