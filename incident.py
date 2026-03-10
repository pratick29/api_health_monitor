from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.core.database import Base


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    endpoint_id = Column(Integer, ForeignKey("endpoints.id", ondelete="CASCADE"), nullable=False, index=True)
    incident_type = Column(String(50), nullable=False)  # "status_code" | "slow_response" | "connection_error"
    status_code = Column(Integer, nullable=True)
    response_time_ms = Column(Float, nullable=True)
    description = Column(Text, nullable=False)
    occurred_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    endpoint = relationship("Endpoint", back_populates="incidents")

    def __repr__(self):
        return (
            f"<Incident(id={self.id}, endpoint_id={self.endpoint_id}, "
            f"type='{self.incident_type}', occurred_at={self.occurred_at})>"
        )
