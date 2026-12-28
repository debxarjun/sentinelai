import json
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import Alert, Anomaly
from app.models.machine import Machine, SensorReading

SENSOR_FEATURES = ("temperature_c", "vibration_mm_s", "pressure_bar", "rpm")


class AnomalyService:
    def __init__(self, models_directory: Path) -> None:
        self.models_directory = models_directory.resolve()
        self.model_path = self.models_directory / "isolation_forest.joblib"
        self.report_path = self.models_directory / "isolation_forest_report.json"

    def is_trained(self) -> bool:
        return self.model_path.is_file() and self.report_path.is_file()

    def ensure_trained(self, database_session: Session, baseline_machine_code: str = "M-001") -> dict | None:
        if self.is_trained():
            return self.get_report()
        machine = database_session.scalar(select(Machine).where(Machine.machine_code == baseline_machine_code))
        if machine is None:
            return None
        reading_ids = list(
            database_session.scalars(
                select(SensorReading.id).where(SensorReading.machine_id == machine.id).limit(20)
            )
        )
        if len(reading_ids) < 20:
            return None
        try:
            return self.train(database_session, baseline_machine_code)
        except ValueError:
            return None

    def train(self, database_session: Session, baseline_machine_code: str) -> dict:
        machine = database_session.scalar(select(Machine).where(Machine.machine_code == baseline_machine_code))
        if machine is None:
            raise ValueError("Baseline machine was not found")
        readings = list(
            database_session.scalars(
                select(SensorReading)
                .where(SensorReading.machine_id == machine.id)
                .order_by(SensorReading.recorded_at)
            )
        )
        if len(readings) < 20:
            raise ValueError("At least 20 baseline readings are required to train the anomaly detector")

        feature_matrix = np.array([[getattr(reading, feature) for feature in SENSOR_FEATURES] for reading in readings])
        pipeline = Pipeline(
            steps=[
                ("scaler", StandardScaler()),
                ("detector", IsolationForest(contamination=0.05, n_estimators=200, random_state=42)),
            ]
        )
        pipeline.fit(feature_matrix)
        trained_at = datetime.now(UTC)
        report = {
            "detector_version": f"iforest-{trained_at.strftime('%Y%m%dT%H%M%SZ')}",
            "trained_at": trained_at.isoformat(),
            "baseline_machine_code": baseline_machine_code,
            "baseline_reading_count": len(readings),
            "features": list(SENSOR_FEATURES),
            "contamination": 0.05,
        }
        self.models_directory.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipeline": pipeline, "report": report}, self.model_path)
        self.report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report

    def get_report(self) -> dict | None:
        if not self.report_path.is_file():
            return None
        return json.loads(self.report_path.read_text(encoding="utf-8"))

    def evaluate_reading(self, database_session: Session, reading_id: UUID) -> Anomaly | None:
        if not self.model_path.is_file():
            return None
        reading = database_session.get(SensorReading, reading_id)
        if reading is None:
            return None
        artifact = joblib.load(self.model_path)
        feature_vector = np.array([[getattr(reading, feature) for feature in SENSOR_FEATURES]])
        pipeline = artifact["pipeline"]
        is_anomaly = pipeline.predict(feature_vector)[0] == -1
        if not is_anomaly:
            return None

        raw_score = float(-pipeline.decision_function(feature_vector)[0])
        severity = "critical" if raw_score >= 0.08 else "warning"
        snapshot = {feature: getattr(reading, feature) for feature in SENSOR_FEATURES}
        anomaly = Anomaly(
            machine_id=reading.machine_id,
            sensor_reading_id=reading.id,
            detector_version=artifact["report"]["detector_version"],
            anomaly_score=raw_score,
            severity=severity,
            signal_snapshot=snapshot,
        )
        database_session.add(anomaly)
        database_session.flush()
        self._create_alert_if_needed(database_session, reading, anomaly, snapshot)
        return anomaly

    @staticmethod
    def _create_alert_if_needed(
        database_session: Session, reading: SensorReading, anomaly: Anomaly, snapshot: dict
    ) -> None:
        dedupe_key = f"anomaly:{reading.machine_id}"
        existing_alert = database_session.scalar(
            select(Alert).where(Alert.dedupe_key == dedupe_key, Alert.status.in_(("open", "acknowledged")))
        )
        if existing_alert is not None:
            return
        category = "critical" if anomaly.severity == "critical" else "warning"
        action = (
            "Stop and inspect the machine before continued operation."
            if category == "critical"
            else "Schedule an inspection and compare against the recent sensor trend."
        )
        database_session.add(
            Alert(
                machine_id=reading.machine_id,
                anomaly_id=anomaly.id,
                category=category,
                alert_type="sensor_anomaly",
                dedupe_key=dedupe_key,
                recommended_action=action,
                sensor_snapshot=snapshot,
            )
        )

