from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MachineCreate(BaseModel):
    machine_code: str = Field(pattern=r"^M-[0-9]{3,}$")
    name: str = Field(min_length=2, max_length=120)
    machine_type: str = Field(min_length=2, max_length=80)
    location: str = Field(default="Unassigned", max_length=120)
    is_simulated: bool = True


class MachineResponse(MachineCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    created_at: datetime
    updated_at: datetime


class SensorReadingCreate(BaseModel):
    temperature_c: float = Field(ge=-50, le=300)
    vibration_mm_s: float = Field(ge=0, le=100)
    pressure_bar: float = Field(ge=0, le=500)
    rpm: float = Field(ge=0, le=100_000)
    operating_state: str = Field(default="running", max_length=32)
    source: str = Field(default="simulator", max_length=32)
    recorded_at: datetime | None = None


class SensorReadingResponse(SensorReadingCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    machine_id: UUID
    created_at: datetime
