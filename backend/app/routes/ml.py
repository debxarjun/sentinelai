from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.config import get_settings
from app.ml.model_service import AI4I_FEATURE_COLUMNS, ModelService
from app.schemas.ml import (
    FailureFeatureVector,
    ModelStatusResponse,
    PredictionResponse,
    TrainModelRequest,
)
from app.security import get_current_user, require_roles

settings = get_settings()
model_service = ModelService(Path(settings.datasets_directory), Path(settings.trained_models_directory))

router = APIRouter(prefix="/ml", tags=["machine learning"])
AuthenticatedUser = Annotated[object, Depends(get_current_user)]
Administrator = Annotated[object, Depends(require_roles("administrator"))]


@router.get("/models/latest", response_model=ModelStatusResponse)
def get_model_status(_: AuthenticatedUser) -> ModelStatusResponse:
    report = model_service.get_report()
    if model_service.model_path.is_file() and report is not None:
        return ModelStatusResponse(trained=True, report=report)
    try:
        report = model_service.ensure_default_model().__dict__
    except (FileNotFoundError, ValueError) as error:
        return ModelStatusResponse(trained=False, report=report, detail=str(error))
    return ModelStatusResponse(trained=True, report=report)


@router.post("/train", response_model=ModelStatusResponse, status_code=status.HTTP_201_CREATED)
def train_model(payload: TrainModelRequest, _: Administrator) -> ModelStatusResponse:
    try:
        report = model_service.train(payload.dataset_name, payload.target_column)
    except FileNotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error)) from error
    return ModelStatusResponse(trained=True, report=report.__dict__)


@router.post("/predict", response_model=PredictionResponse)
def predict_failure(payload: FailureFeatureVector, _: AuthenticatedUser) -> PredictionResponse:
    features = dict(zip(AI4I_FEATURE_COLUMNS, payload.model_dump().values(), strict=True))
    try:
        if not model_service.model_path.is_file():
            model_service.ensure_default_model()
        probability, uncertainty, model_version = model_service.predict(features)
    except (FileNotFoundError, ValueError) as error:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
    return PredictionResponse(
        failure_probability=probability,
        uncertainty_stddev=uncertainty,
        model_version=model_version,
    )

