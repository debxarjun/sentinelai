from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.ml.anomaly_service import AnomalyService
from app.models.alert import Alert, Anomaly
from app.schemas.alerts import AlertResponse, AnomalyResponse
from app.security import get_current_user, require_roles


class DetectorStatus(BaseModel):
    trained: bool
    report: dict | None = None


class TrainDetectorRequest(BaseModel):
    baseline_machine_code: str = Field(default="M-001", pattern=r"^M-[0-9]{3,}$")


settings = get_settings()
anomaly_service = AnomalyService(Path(settings.trained_models_directory))
router = APIRouter(tags=["anomaly detection and alerts"])
AuthenticatedUser = Annotated[object, Depends(get_current_user)]
Administrator = Annotated[object, Depends(require_roles("administrator"))]


@router.get("/anomaly-detector/status", response_model=DetectorStatus)
def detector_status(_: AuthenticatedUser) -> DetectorStatus:
    report = anomaly_service.get_report()
    return DetectorStatus(trained=report is not None, report=report)


@router.post("/anomaly-detector/train", response_model=DetectorStatus, status_code=status.HTTP_201_CREATED)
def train_detector(
    payload: TrainDetectorRequest, _: Administrator, database_session: Annotated[Session, Depends(get_db)]
) -> DetectorStatus:
    try:
        report = anomaly_service.train(database_session, payload.baseline_machine_code)
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    return DetectorStatus(trained=True, report=report)


@router.get("/anomalies", response_model=list[AnomalyResponse])
def list_anomalies(
    _: AuthenticatedUser,
    database_session: Annotated[Session, Depends(get_db)],
    severity: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Anomaly]:
    statement = select(Anomaly).order_by(desc(Anomaly.created_at)).limit(limit)
    if severity is not None:
        statement = statement.where(Anomaly.severity == severity)
    return list(database_session.scalars(statement))


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(
    _: AuthenticatedUser,
    database_session: Annotated[Session, Depends(get_db)],
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Alert]:
    statement = select(Alert).order_by(desc(Alert.created_at)).limit(limit)
    if status_filter is not None:
        statement = statement.where(Alert.status == status_filter)
    return list(database_session.scalars(statement))
