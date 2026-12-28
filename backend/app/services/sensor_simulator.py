import asyncio
import random
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlalchemy import select

from app.database import SessionLocal
from app.ml.anomaly_service import AnomalyService
from app.models.machine import Machine, SensorReading
from app.realtime.websocket_manager import websocket_manager


@dataclass
class SimulationState:
    tick: int = 0
    running: bool = False
    machine_ticks: dict[UUID, int] = field(default_factory=dict)


class SensorSimulator:
    def __init__(self, interval_seconds: float, anomaly_service: AnomalyService) -> None:
        self.interval_seconds = interval_seconds
        self.anomaly_service = anomaly_service
        self.state = SimulationState()

    @staticmethod
    def _noise(amount: float) -> float:
        return random.uniform(-amount, amount)

    def _reading_values(self, machine: Machine, machine_tick: int) -> dict[str, float | str]:
        temperature, vibration, pressure, rpm = 66.0, 1.4, 142.0, 1450.0
        profile = machine.machine_code
        if profile == "M-002":
            temperature = min(98.0, 65.0 + (machine_tick * 0.35))
        elif profile == "M-003":
            vibration = 6.5 + self._noise(1.2)
        elif profile == "M-004":
            pressure = 142.0 + (18.0 if machine_tick % 2 else -20.0) + self._noise(6.0)
        elif profile == "M-005":
            rpm = 1450.0 + (320.0 if machine_tick % 3 == 0 else -220.0) + self._noise(80.0)
        elif profile == "M-006":
            temperature, vibration, pressure, rpm = 94.0, 7.2, 171.0, 1830.0

        return {
            "temperature_c": round(temperature + self._noise(1.2), 2),
            "vibration_mm_s": round(vibration + self._noise(0.25), 2),
            "pressure_bar": round(pressure + self._noise(2.0), 2),
            "rpm": round(rpm + self._noise(25.0), 2),
            "operating_state": "running",
            "source": "simulator",
        }

    async def run(self) -> None:
        self.state.running = True
        while self.state.running:
            with SessionLocal() as database_session:
                machines = list(
                    database_session.scalars(
                        select(Machine).where(Machine.is_simulated.is_(True)).order_by(Machine.machine_code)
                    )
                )
                for machine in machines:
                    machine_tick = self.state.machine_ticks.get(machine.id, 0) + 1
                    self.state.machine_ticks[machine.id] = machine_tick
                    reading = SensorReading(
                        machine_id=machine.id,
                        recorded_at=datetime.now(UTC),
                        **self._reading_values(machine, machine_tick),
                    )
                    database_session.add(reading)
                    database_session.flush()
                    if machine.machine_code == "M-001":
                        self.anomaly_service.ensure_trained(database_session, machine.machine_code)
                    self.anomaly_service.evaluate_reading(database_session, reading.id)
                    await websocket_manager.broadcast_telemetry(machine.id, jsonable_encoder(reading))
                database_session.commit()
                self.state.tick += 1
            await asyncio.sleep(self.interval_seconds)

    def stop(self) -> None:
        self.state.running = False

