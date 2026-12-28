from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.machine import Machine, SensorReading
from app.schemas.machine import (
    MachineCreate,
    MachineResponse,
    SensorReadingCreate,
    SensorReadingResponse,
)
from app.security import get_current_user, require_roles

router = APIRouter(prefix="/machines", tags=["machines"])
AuthenticatedUser = Annotated[object, Depends(get_current_user)]
ManagerUser = Annotated[object, Depends(require_roles("administrator", "maintenance_manager"))]


def get_machine_or_404(database_session: Session, machine_id: UUID) -> Machine:
    machine = database_session.get(Machine, machine_id)
    if machine is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found")
    return machine


@router.get("", response_model=list[MachineResponse])
def list_machines(
    _: AuthenticatedUser,
    database_session: Annotated[Session, Depends(get_db)],
    status_filter: str | None = Query(default=None, alias="status"),
) -> list[Machine]:
    statement = select(Machine).order_by(Machine.machine_code)
    if status_filter is not None:
        statement = statement.where(Machine.status == status_filter)
    return list(database_session.scalars(statement))


@router.post("", response_model=MachineResponse, status_code=status.HTTP_201_CREATED)
def create_machine(
    payload: MachineCreate,
    _: ManagerUser,
    database_session: Annotated[Session, Depends(get_db)],
) -> Machine:
    if database_session.scalar(select(Machine).where(Machine.machine_code == payload.machine_code)):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Machine code already exists")
    machine = Machine(**payload.model_dump())
    database_session.add(machine)
    database_session.commit()
    database_session.refresh(machine)
    return machine


@router.get("/{machine_id}", response_model=MachineResponse)
def get_machine(
    machine_id: UUID, _: AuthenticatedUser, database_session: Annotated[Session, Depends(get_db)]
) -> Machine:
    return get_machine_or_404(database_session, machine_id)


@router.post("/{machine_id}/telemetry", response_model=SensorReadingResponse, status_code=status.HTTP_201_CREATED)
def create_sensor_reading(
    machine_id: UUID,
    payload: SensorReadingCreate,
    _: ManagerUser,
    database_session: Annotated[Session, Depends(get_db)],
) -> SensorReading:
    get_machine_or_404(database_session, machine_id)
    values = payload.model_dump()
    values["recorded_at"] = values["recorded_at"] or datetime.now(UTC)
    reading = SensorReading(machine_id=machine_id, **values)
    database_session.add(reading)
    database_session.commit()
    database_session.refresh(reading)
    return reading


@router.get("/{machine_id}/telemetry", response_model=list[SensorReadingResponse])
def list_sensor_readings(
    machine_id: UUID,
    _: AuthenticatedUser,
    database_session: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=100, ge=1, le=500),
) -> list[SensorReading]:
    get_machine_or_404(database_session, machine_id)
    statement = (
        select(SensorReading)
        .where(SensorReading.machine_id == machine_id)
        .order_by(desc(SensorReading.recorded_at))
        .limit(limit)
    )
    return list(database_session.scalars(statement))
