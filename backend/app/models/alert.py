from uuid import UUID

from sqlalchemy import ForeignKey, JSON, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.base import UUIDTimestampMixin


class Anomaly(UUIDTimestampMixin, Base):
    __tablename__ = "anomalies"

    machine_id: Mapped[UUID] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    sensor_reading_id: Mapped[UUID] = mapped_column(ForeignKey("sensor_readings.id", ondelete="CASCADE"))
    detector_version: Mapped[str] = mapped_column(String(64))
    anomaly_score: Mapped[float] = mapped_column(Float)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    signal_snapshot: Mapped[dict] = mapped_column(JSON)


class Alert(UUIDTimestampMixin, Base):
    __tablename__ = "alerts"

    machine_id: Mapped[UUID] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    anomaly_id: Mapped[UUID] = mapped_column(ForeignKey("anomalies.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(16), index=True)
    alert_type: Mapped[str] = mapped_column(String(64))
    dedupe_key: Mapped[str] = mapped_column(String(128), index=True)
    status: Mapped[str] = mapped_column(String(16), default="open", index=True)
    recommended_action: Mapped[str] = mapped_column(String(500))
    sensor_snapshot: Mapped[dict] = mapped_column(JSON)
