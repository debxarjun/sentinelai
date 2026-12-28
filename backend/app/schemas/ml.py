from typing import Literal

from pydantic import BaseModel, Field


class TrainModelRequest(BaseModel):
    dataset_name: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]*\.csv$")
    target_column: str = Field(default="Machine failure", min_length=1, max_length=120)


class ModelStatusResponse(BaseModel):
    trained: bool
    report: dict | None = None
    detail: str | None = None


class FailureFeatureVector(BaseModel):
    air_temperature_k: float = Field(ge=150, le=500)
    process_temperature_k: float = Field(ge=150, le=500)
    rotational_speed_rpm: float = Field(ge=0, le=50_000)
    torque_nm: float = Field(ge=0, le=10_000)
    tool_wear_min: float = Field(ge=0, le=100_000)


class PredictionResponse(BaseModel):
    failure_probability: float
    uncertainty_stddev: float
    model_version: str
    estimate_scope: Literal["model_estimate_not_guaranteed"] = "model_estimate_not_guaranteed"
    note: str = "This is a model estimate, not a guaranteed failure or remaining-useful-life prediction."

