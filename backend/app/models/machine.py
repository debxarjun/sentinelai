from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import UUIDTimestampMixin


class Machine(UUIDTimestampMixin, Base):
    __tablename__ = "machines"

    machine_code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    machine_type: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(32), default="operational", index=True)
    location: Mapped[str] = mapped_column(String(120), default="Unassigned")
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True)
    readings: Mapped[list["SensorReading"]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )


class SensorReading(UUIDTimestampMixin, Base):
    __tablename__ = "sensor_readings"
    __table_args__ = (Index("ix_sensor_readings_machine_recorded", "machine_id", "recorded_at"),)

    machine_id: Mapped[UUID] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    temperature_c: Mapped[float] = mapped_column(Float)
    vibration_mm_s: Mapped[float] = mapped_column(Float)
    pressure_bar: Mapped[float] = mapped_column(Float)
    rpm: Mapped[float] = mapped_column(Float)
    operating_state: Mapped[str] = mapped_column(String(32), default="running")
    source: Mapped[str] = mapped_column(String(32), default="simulator")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, index=True)
    machine: Mapped[Machine] = relationship(back_populates="readings")
