import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

AI4I_FEATURE_COLUMNS = (
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
)


@dataclass(frozen=True)
class TrainingReport:
    model_version: str
    trained_at: str
    dataset_name: str
    dataset_sha256: str
    target_column: str
    feature_columns: list[str]
    sample_count: int
    positive_samples: int
    metrics: dict[str, float | list[list[int]]]


class ModelService:
    def __init__(self, datasets_directory: Path, models_directory: Path) -> None:
        self.datasets_directory = datasets_directory.resolve()
        self.models_directory = models_directory.resolve()
        self.model_path = self.models_directory / "failure_classifier.joblib"
        self.report_path = self.models_directory / "failure_classifier_report.json"

    def _resolve_dataset(self, dataset_name: str) -> Path:
        candidate = (self.datasets_directory / dataset_name).resolve()
        if self.datasets_directory not in candidate.parents or candidate.suffix.lower() != ".csv":
            raise ValueError("Dataset must be a CSV file located inside the datasets directory")
        if not candidate.is_file():
            raise FileNotFoundError(f"Dataset '{dataset_name}' was not found")
        return candidate

    @staticmethod
    def _dataset_hash(dataset_path: Path) -> str:
        return hashlib.sha256(dataset_path.read_bytes()).hexdigest()

    def ensure_default_model(self, dataset_name: str = "ai4i2020.csv") -> TrainingReport:
        dataset_path = self._resolve_dataset(dataset_name)
        dataset_sha256 = self._dataset_hash(dataset_path)
        report = self.get_report()
        if (
            self.model_path.is_file()
            and report is not None
            and report.get("dataset_sha256") == dataset_sha256
        ):
            return TrainingReport(**report)
        return self.train(dataset_name)

    def train(self, dataset_name: str, target_column: str = "Machine failure") -> TrainingReport:
        dataset_path = self._resolve_dataset(dataset_name)
        dataframe = pd.read_csv(dataset_path)
        missing_columns = set(AI4I_FEATURE_COLUMNS).union({target_column}).difference(dataframe.columns)
        if missing_columns:
            raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing_columns))}")

        features = dataframe.loc[:, AI4I_FEATURE_COLUMNS]
        target = pd.to_numeric(dataframe[target_column], errors="raise")
        if not set(target.unique()).issubset({0, 1}):
            raise ValueError("The target column must use binary 0 (no failure) and 1 (failure) labels")
        if target.nunique() < 2:
            raise ValueError("Training requires both failure and non-failure examples")
        if len(dataframe) < 50:
            raise ValueError("Training requires at least 50 rows")

        train_features, test_features, train_target, test_target = train_test_split(
            features, target, test_size=0.2, random_state=42, stratify=target
        )
        pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=300,
                        class_weight="balanced",
                        min_samples_leaf=2,
                        random_state=42,
                        n_jobs=-1,
                    ),
                ),
            ]
        )
        pipeline.fit(train_features, train_target)
        probabilities = pipeline.predict_proba(test_features)[:, 1]
        predictions = (probabilities >= 0.5).astype(int)
        trained_at = datetime.now(UTC)
        model_version = f"rf-{trained_at.strftime('%Y%m%dT%H%M%SZ')}"
        report = TrainingReport(
            model_version=model_version,
            trained_at=trained_at.isoformat(),
            dataset_name=dataset_path.name,
            dataset_sha256=self._dataset_hash(dataset_path),
            target_column=target_column,
            feature_columns=list(AI4I_FEATURE_COLUMNS),
            sample_count=len(dataframe),
            positive_samples=int(target.sum()),
            metrics={
                "precision": float(precision_score(test_target, predictions, zero_division=0)),
                "recall": float(recall_score(test_target, predictions, zero_division=0)),
                "f1": float(f1_score(test_target, predictions, zero_division=0)),
                "roc_auc": float(roc_auc_score(test_target, probabilities)),
                "average_precision": float(average_precision_score(test_target, probabilities)),
                "confusion_matrix": confusion_matrix(test_target, predictions).tolist(),
            },
        )
        self.models_directory.mkdir(parents=True, exist_ok=True)
        joblib.dump({"pipeline": pipeline, "report": asdict(report)}, self.model_path)
        self.report_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")
        return report

    def get_report(self) -> dict[str, Any] | None:
        if not self.report_path.is_file():
            return None
        return json.loads(self.report_path.read_text(encoding="utf-8"))

    def predict(self, feature_values: dict[str, float]) -> tuple[float, float, str]:
        if not self.model_path.is_file():
            raise FileNotFoundError("No trained model is available")
        artifact = joblib.load(self.model_path)
        feature_frame = pd.DataFrame([feature_values], columns=AI4I_FEATURE_COLUMNS)
        pipeline = artifact["pipeline"]
        probability = float(pipeline.predict_proba(feature_frame)[:, 1][0])
        imputed_features = pipeline.named_steps["imputer"].transform(feature_frame)
        tree_probabilities = [
            estimator.predict_proba(imputed_features)[:, 1][0]
            for estimator in pipeline.named_steps["classifier"].estimators_
        ]
        uncertainty = float(pd.Series(tree_probabilities).std(ddof=0))
        return probability, uncertainty, artifact["report"]["model_version"]

