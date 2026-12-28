from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AnomalyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    machine_id: UUID
    sensor_reading_id: UUID
    detector_version: str
    anomaly_score: float
    severity: str
    signal_snapshot: dict
    created_at: datetime


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    machine_id: UUID
    anomaly_id: UUID | None
    category: str
    alert_type: str
    status: str
    recommended_action: str
    sensor_snapshot: dict
    created_at: datetime
