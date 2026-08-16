"""Reproducible experiment execution.

The API imports this module without importing optional GPU/boosting libraries.
Models are resolved lazily inside the worker so the web service remains healthy
when an optional algorithm is not installed.
"""

from __future__ import annotations

import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import joblib
import numpy as np
import pandas as pd
from celery import Celery
from celery.utils.log import get_task_logger
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    AdaBoostClassifier,
    ExtraTreesClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from sqlalchemy.orm import Session

from backend import database, models
from backend.algorithms import DEFAULT_PARAMETERS
from backend.config import settings

logger = get_task_logger(__name__)

celery_app = Celery(
    "nexus_worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.TASK_ALWAYS_EAGER,
    task_eager_propagates=False,
    task_track_started=True,
)


class ExperimentCancelled(Exception):
    """Raised internally when a user cancels a running experiment."""


def _now() -> datetime:
    return datetime.now(UTC)


def _set_state(db: Session, experiment: models.Experiment, state: models.ExperimentState) -> None:
    experiment.state = state
    db.commit()


def _start_log(db: Session, experiment_id: int, name: str, task_id: str | None) -> models.TaskLog:
    task_log = models.TaskLog(
        experiment_id=experiment_id,
        celery_task_id=task_id,
        name=name,
        status="RUNNING",
        started_at=_now(),
    )
    db.add(task_log)
    db.commit()
    db.refresh(task_log)
    return task_log


def _finish_log(
    db: Session,
    task_log: models.TaskLog,
    status: str,
    started: float,
    logs: dict[str, Any] | None = None,
) -> None:
    task_log.status = status
    task_log.duration_sec = time.monotonic() - started
    task_log.completed_at = _now()
    task_log.logs = logs
    db.commit()


def _build_estimator(algorithm: str, params: dict[str, Any], seed: int) -> Any:
    params = dict(params)
    params.setdefault("random_state", seed)
    if algorithm == "LogisticRegression":
        return LogisticRegression(**params)
    if algorithm == "RandomForest":
        return RandomForestClassifier(**params)
    if algorithm == "ExtraTrees":
        return ExtraTreesClassifier(**params)
    if algorithm == "GradientBoosting":
        return GradientBoostingClassifier(**params)
    if algorithm == "DecisionTree":
        return DecisionTreeClassifier(**params)
    if algorithm == "AdaBoost":
        return AdaBoostClassifier(**params)
    if algorithm == "SVC":
        return SVC(**params)
    if algorithm == "KNeighbors":
        params.pop("random_state", None)
        return KNeighborsClassifier(**params)
    if algorithm == "GaussianNB":
        params.pop("random_state", None)
        return GaussianNB(**params)
    if algorithm == "MLP":
        params["hidden_layer_sizes"] = tuple(params.get("hidden_layer_sizes", [64]))
        return MLPClassifier(**params)
    if algorithm == "LightGBM":
        try:
            from lightgbm import LGBMClassifier
        except ImportError as exc:
            raise RuntimeError("LightGBM is not installed for this worker") from exc
        return LGBMClassifier(**params)
    if algorithm == "XGBoost":
        try:
            from xgboost import XGBClassifier
        except ImportError as exc:
            raise RuntimeError("XGBoost is not installed for this worker") from exc
        params.setdefault("eval_metric", "logloss")
        return XGBClassifier(**params)
    raise ValueError(f"Unsupported algorithm: {algorithm}")


def _make_pipeline(X: pd.DataFrame, algorithm: str, params: dict[str, Any], seed: int) -> Pipeline:
    numeric_columns = X.select_dtypes(include=["number"]).columns.tolist()
    categorical_columns = [column for column in X.columns if column not in numeric_columns]
    transformers: list[tuple[str, Any, list[str]]] = []
    if numeric_columns:
        transformers.append(
            (
                "numeric",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]
                ),
                numeric_columns,
            )
        )
    if categorical_columns:
        transformers.append(
            (
                "categorical",
                Pipeline(
                    [
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "encoder",
                            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                        ),
                    ]
                ),
                categorical_columns,
            )
        )
    if not transformers:
        raise ValueError("Dataset has no usable feature columns")
    return Pipeline(
        [
            ("preprocessor", ColumnTransformer(transformers=transformers)),
            ("model", _build_estimator(algorithm, params, seed)),
        ]
    )


def _calculate_metrics(model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict[str, float]:
    predictions = model.predict(X_test)
    metrics: dict[str, float] = {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "f1": float(f1_score(y_test, predictions, average="weighted", zero_division=0)),
        "precision": float(precision_score(y_test, predictions, average="weighted", zero_division=0)),
        "recall": float(recall_score(y_test, predictions, average="weighted", zero_division=0)),
    }
    if hasattr(model, "predict_proba"):
        try:
            probabilities = model.predict_proba(X_test)
            if len(model.classes_) == 2:
                metrics["roc_auc"] = float(roc_auc_score(y_test, probabilities[:, 1]))
            else:
                metrics["roc_auc"] = float(roc_auc_score(y_test, probabilities, multi_class="ovr", average="weighted"))
        except (ValueError, AttributeError):
            pass
    return metrics


def _encode_target(target: pd.Series) -> tuple[pd.Series, list[str]]:
    """Normalize arbitrary CSV class labels for every estimator.

    Most scikit-learn estimators accept string classes, but XGBoost requires
    contiguous integer labels. Encoding once at the worker boundary keeps all
    supported models consistent while preserving the original class order for
    consumers of the metrics artifact.
    """

    if target.isna().any():
        raise ValueError("Target must not contain missing values")
    encoder = LabelEncoder()
    labels = target.astype(str)
    encoded = pd.Series(encoder.fit_transform(labels), index=target.index, name=target.name)
    return encoded, [str(value) for value in encoder.classes_]


def _write_artifact(
    db: Session,
    experiment_id: int,
    run_id: int | None,
    filename: str,
    payload: bytes,
    content_type: str,
    artifact_type: str,
) -> models.Artifact:
    settings.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    path = settings.ARTIFACT_DIR / filename
    path.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()
    artifact = models.Artifact(
        type=artifact_type,
        uri=str(path.resolve()),
        hash=digest,
        version=1,
        filename=filename,
        content_type=content_type,
        size_bytes=len(payload),
        experiment_id=experiment_id,
        run_id=run_id,
    )
    db.add(artifact)
    db.commit()
    return artifact


def _try_log_mlflow(experiment: models.Experiment, run: models.Run, metrics: dict[str, Any]) -> str | None:
    try:
        import mlflow

        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(experiment.name)
        with mlflow.start_run(run_name=f"run-{run.id}") as ml_run:
            mlflow.log_params(run.hyperparameters)
            mlflow.log_metrics({key: float(value) for key, value in metrics.items()})
            mlflow.set_tags({"dataset_version": str(experiment.dataset_version_id)})
            return cast(str, ml_run.info.run_id)
    except Exception as exc:  # tracking is a mirror, never the source of truth
        logger.warning("mlflow_logging_failed: %s", exc)
        return None


@celery_app.task(  # type: ignore[untyped-decorator]
    bind=True,
    name="experiments.run",
    autoretry_for=(ConnectionError,),
    retry_backoff=True,
    max_retries=2,
)
def run_experiment_task(self: Any, experiment_id: int, random_seed: int = 42) -> dict[str, Any]:
    """Run all selected pipelines and persist every result."""

    db = database.SessionLocal()
    experiment = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if experiment is None:
        db.close()
        raise ValueError("Experiment not found")
    started_total = time.monotonic()
    try:
        validation_log = _start_log(db, experiment_id, "data_validation", self.request.id)
        validation_started = time.monotonic()
        _set_state(db, experiment, models.ExperimentState.DATA_VALIDATION)
        dataset_version = experiment.dataset_version
        if dataset_version is None or not Path(dataset_version.filepath).is_file():
            raise ValueError("Dataset file is not available")
        dataframe = pd.read_csv(dataset_version.filepath)
        if experiment.target_column not in dataframe.columns:
            raise ValueError(f"Target column '{experiment.target_column}' does not exist")
        if dataframe.shape[0] < 10:
            raise ValueError("At least 10 rows are required for cross-validation")
        target = dataframe[experiment.target_column]
        if target.nunique(dropna=False) < 2:
            raise ValueError("Target must contain at least two classes")
        y, target_classes = _encode_target(target)
        _finish_log(
            db,
            validation_log,
            "COMPLETED",
            validation_started,
            {"rows": int(dataframe.shape[0]), "columns": int(dataframe.shape[1])},
        )

        feature_log = _start_log(db, experiment_id, "feature_engineering", self.request.id)
        feature_started = time.monotonic()
        _set_state(db, experiment, models.ExperimentState.FEATURE_ENGINEERING)
        X = dataframe.drop(columns=[experiment.target_column])
        _finish_log(
            db,
            feature_log,
            "COMPLETED",
            feature_started,
            {"numeric_features": int(len(X.select_dtypes(include=["number"]).columns))},
        )

        min_class_count = int(y.value_counts(dropna=False).min())
        n_splits = min(5, min_class_count)
        if n_splits < 2:
            raise ValueError("Each target class needs at least two rows")
        from sklearn.model_selection import StratifiedKFold

        training_log = _start_log(db, experiment_id, "cross_validation", self.request.id)
        training_started = time.monotonic()
        _set_state(db, experiment, models.ExperimentState.CROSS_VALIDATION)
        splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_seed)
        completed_runs: list[models.Run] = []
        for pipeline_record in experiment.pipelines:
            if experiment.state.value == models.ExperimentState.CANCELLED.value:
                raise ExperimentCancelled()
            algorithm = pipeline_record.algorithm_name
            params = DEFAULT_PARAMETERS[algorithm]
            run = models.Run(
                pipeline_id=pipeline_record.id,
                hyperparameters=params,
                status="RUNNING",
            )
            db.add(run)
            db.commit()
            db.refresh(run)
            fold_metrics: list[dict[str, float]] = []
            for fold_index, (train_index, test_index) in enumerate(splitter.split(X, y), start=1):
                if experiment.state.value == models.ExperimentState.CANCELLED.value:
                    raise ExperimentCancelled()
                model = _make_pipeline(X, algorithm, params, random_seed)
                X_train, X_test = X.iloc[train_index], X.iloc[test_index]
                y_train, y_test = y.iloc[train_index], y.iloc[test_index]
                model.fit(X_train, y_train)
                metrics = _calculate_metrics(model, X_test, y_test)
                fold_metrics.append(metrics)
                db.add(models.Fold(run_id=run.id, fold_index=fold_index, metrics=metrics))
                db.commit()
            aggregate = {
                key: float(np.mean([metrics[key] for metrics in fold_metrics if key in metrics]))
                for key in {metric for item in fold_metrics for metric in item}
            }
            run.mean_accuracy = aggregate.get("accuracy")
            run.mean_f1 = aggregate.get("f1")
            run.metrics = aggregate
            run.status = "COMPLETED"
            run.completed_at = _now()
            run.mlflow_run_id = _try_log_mlflow(experiment, run, aggregate)
            db.commit()
            db.refresh(run)
            completed_runs.append(run)
        _finish_log(
            db,
            training_log,
            "COMPLETED",
            training_started,
            {"pipelines": len(completed_runs), "folds": n_splits},
        )

        evaluation_log = _start_log(db, experiment_id, "model_registry", self.request.id)
        evaluation_started = time.monotonic()
        _set_state(db, experiment, models.ExperimentState.MODEL_REGISTRY)
        best_run = max(completed_runs, key=lambda item: item.mean_f1 or 0.0)
        best_pipeline = best_run.pipeline
        final_model = _make_pipeline(
            X,
            best_pipeline.algorithm_name,
            best_run.hyperparameters,
            random_seed,
        )
        final_model.fit(X, y)
        model_filename = f"experiment-{experiment_id}-run-{best_run.id}.joblib"
        model_path = settings.ARTIFACT_DIR / model_filename
        settings.ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
        joblib.dump(final_model, model_path)
        model_bytes = model_path.read_bytes()
        model_artifact = _write_artifact(
            db,
            experiment_id,
            best_run.id,
            model_filename,
            model_bytes,
            "application/octet-stream",
            "model",
        )
        best_run.model_uri = str(model_path.resolve())
        experiment.best_run_id = best_run.id
        metrics_payload = {
            **(best_run.metrics or {}),
            "target_encoding": "LabelEncoder",
            "target_classes": target_classes,
        }
        _write_artifact(
            db,
            experiment_id,
            best_run.id,
            f"experiment-{experiment_id}-metrics.json",
            json.dumps(metrics_payload, indent=2).encode("utf-8"),
            "application/json",
            "metrics",
        )
        _finish_log(
            db,
            evaluation_log,
            "COMPLETED",
            evaluation_started,
            {"best_run_id": best_run.id, "artifact_id": model_artifact.id},
        )
        _set_state(db, experiment, models.ExperimentState.COMPLETED)
        experiment.completed_at = _now()
        db.commit()
        return {"status": "completed", "experiment_id": experiment_id, "best_run_id": best_run.id}
    except ExperimentCancelled:
        experiment.state = models.ExperimentState.CANCELLED
        experiment.completed_at = _now()
        db.commit()
        return {"status": "cancelled", "experiment_id": experiment_id}
    except Exception as exc:
        logger.exception("experiment_failed experiment_id=%s", experiment_id)
        experiment.state = models.ExperimentState.FAILED
        experiment.error_message = str(exc)[:1000]
        experiment.completed_at = _now()
        failed_log = _start_log(db, experiment_id, "experiment", getattr(self.request, "id", None))
        _finish_log(
            db,
            failed_log,
            "FAILED",
            max(0.0, time.monotonic() - started_total),
            {"error": str(exc)},
        )
        db.commit()
        return {"status": "failed", "experiment_id": experiment_id, "error": str(exc)}
    finally:
        db.close()
