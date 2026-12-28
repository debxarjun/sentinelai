import logging
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import SessionLocal
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.machines import router as machines_router
from app.routes.ml import model_service, router as ml_router
from app.routes.anomalies import anomaly_service, router as anomalies_router
from app.routes.realtime import router as realtime_router
from app.routes.simulation import create_simulation_router
from app.services.bootstrap import seed_roles_and_admin
from app.services.sensor_simulator import SensorSimulator

settings = get_settings()
logging.basicConfig(level=settings.log_level)
sensor_simulator = SensorSimulator(settings.simulation_interval_seconds, anomaly_service)

@asynccontextmanager
async def lifespan(_: FastAPI):
    with SessionLocal() as database_session:
        seed_roles_and_admin(database_session)
        report = model_service.ensure_default_model()
        logging.getLogger(__name__).info(
            "Failure risk model %s ready with %s training rows", report.model_version, report.sample_count
        )
        anomaly_report = anomaly_service.ensure_trained(database_session)
        if anomaly_report is not None:
            logging.getLogger(__name__).info(
                "Anomaly detector %s ready with %s baseline readings",
                anomaly_report["detector_version"],
                anomaly_report["baseline_reading_count"],
            )
    simulation_task = None
    if settings.simulation_enabled:
        simulation_task = asyncio.create_task(sensor_simulator.run())
    try:
        yield
    finally:
        sensor_simulator.stop()
        if simulation_task is not None:
            simulation_task.cancel()
            try:
                await simulation_task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Industrial intelligence and predictive-maintenance API.",
    docs_url="/docs",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health_router, prefix=settings.api_v1_prefix)
app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(machines_router, prefix=settings.api_v1_prefix)
app.include_router(ml_router, prefix=settings.api_v1_prefix)
app.include_router(anomalies_router, prefix=settings.api_v1_prefix)
app.include_router(create_simulation_router(sensor_simulator), prefix=settings.api_v1_prefix)
app.include_router(realtime_router)

