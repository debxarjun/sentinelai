from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.security import get_current_user
from app.services.sensor_simulator import SensorSimulator


class SimulationStatus(BaseModel):
    running: bool
    interval_seconds: float
    ticks_completed: int
    machine_profiles: dict[str, str]


def create_simulation_router(simulator: SensorSimulator) -> APIRouter:
    router = APIRouter(prefix="/simulation", tags=["simulation"])

    @router.get("/status", response_model=SimulationStatus)
    def get_simulation_status(_: Annotated[object, Depends(get_current_user)]) -> SimulationStatus:
        return SimulationStatus(
            running=simulator.state.running,
            interval_seconds=simulator.interval_seconds,
            ticks_completed=simulator.state.tick,
            machine_profiles={
                "M-001": "normal operation",
                "M-002": "gradual temperature increase",
                "M-003": "excessive vibration",
                "M-004": "pressure instability",
                "M-005": "abnormal rotational speed",
                "M-006": "multiple simultaneous anomalies",
            },
        )

    return router
