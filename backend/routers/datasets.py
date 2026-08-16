"""Secure dataset upload, profiling, and version endpoints."""

from __future__ import annotations

import hashlib
import math
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from sqlalchemy.exc import IntegrityError

from backend import auth, dependencies, models, schemas
from backend.config import settings

router = APIRouter(prefix="/datasets", tags=["datasets"])
ALLOWED_SUFFIXES = {".csv"}


def _clean_float(value: Any) -> float | None:
    if value is None or pd.isna(value) or (isinstance(value, float) and math.isinf(value)):
        return None
    return float(value)


def compute_advanced_profile(df: pd.DataFrame, target_column: str | None = None) -> dict[str, Any]:
    if df.empty:
        raise ValueError("Dataset must contain at least one row")
    if len(df.columns) == 0:
        raise ValueError("Dataset must contain at least one column")

    rows, columns = df.shape
    schema_stats: dict[str, int] = {
        "numeric": 0,
        "categorical": 0,
        "datetime": 0,
        "boolean": 0,
    }
    descriptive_stats: dict[str, dict[str, float | None]] = {}
    constant_columns: list[str] = []
    high_cardinality: list[str] = []

    for column in df.columns:
        series = df[column]
        dtype = series.dtype
        if pd.api.types.is_bool_dtype(dtype):
            schema_stats["boolean"] += 1
        elif pd.api.types.is_numeric_dtype(dtype):
            schema_stats["numeric"] += 1
            descriptive_stats[str(column)] = {
                "mean": _clean_float(series.mean()),
                "median": _clean_float(series.median()),
                "std": _clean_float(series.std()),
                "skew": _clean_float(series.skew()),
                "kurtosis": _clean_float(series.kurtosis()),
            }
        elif pd.api.types.is_datetime64_any_dtype(dtype):
            schema_stats["datetime"] += 1
        else:
            schema_stats["categorical"] += 1

        unique_count = int(series.nunique(dropna=False))
        if unique_count <= 1:
            constant_columns.append(str(column))
        if rows >= 100 and unique_count / rows >= 0.95:
            high_cardinality.append(str(column))

    missing_cells = int(df.isna().sum().sum())
    target_stats: dict[str, Any] = {}
    warnings: list[str] = []
    if target_column:
        if target_column not in df.columns:
            raise ValueError(f"Target column '{target_column}' does not exist")
        target_counts = df[target_column].value_counts(normalize=True, dropna=False)
        target_stats = {
            "name": target_column,
            "classes": int(df[target_column].nunique(dropna=False)),
            "class_balance": {str(key): float(value) for key, value in target_counts.items()},
        }
    if constant_columns:
        warnings.append("Constant columns may not provide predictive signal")
    if high_cardinality:
        warnings.append("High-cardinality columns may contain identifiers or leakage")
    if missing_cells:
        warnings.append("Missing values require preprocessing before training")

    return {
        "general_stats": {
            "rows": rows,
            "columns": columns,
            "memory_usage_mb": float(df.memory_usage(deep=True).sum() / (1024 * 1024)),
        },
        "schema_stats": schema_stats,
        "quality_stats": {
            "missing_pct": float(missing_cells / (rows * columns) * 100),
            "duplicates": int(df.duplicated().sum()),
            "constant_columns": constant_columns,
            "high_cardinality": high_cardinality,
        },
        "target_stats": target_stats,
        "descriptive_stats": descriptive_stats,
        "warnings": warnings,
    }


def _save_upload(file: UploadFile) -> tuple[Path, str, int, bool]:
    original_name = Path(file.filename or "dataset.csv").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_SUFFIXES:
        raise HTTPException(status_code=415, detail="Only CSV datasets are currently supported")

    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    temporary_path = settings.UPLOAD_DIR / f".{uuid.uuid4().hex}.part"
    digest = hashlib.sha256()
    size = 0
    try:
        with temporary_path.open("wb") as destination:
            while chunk := file.file.read(1024 * 1024):
                size += len(chunk)
                if size > settings.MAX_UPLOAD_SIZE_BYTES:
                    raise HTTPException(status_code=413, detail="Dataset exceeds the upload limit")
                digest.update(chunk)
                destination.write(chunk)
        sha256 = digest.hexdigest()
        final_path = settings.UPLOAD_DIR / f"{sha256}{suffix}"
        created = not final_path.exists()
        if final_path.exists():
            temporary_path.unlink(missing_ok=True)
        else:
            temporary_path.replace(final_path)
        return final_path, original_name, size, created
    except HTTPException:
        temporary_path.unlink(missing_ok=True)
        raise
    except OSError as exc:
        temporary_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Could not store dataset") from exc


@router.post("", response_model=schemas.DatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    db: auth.DbSession,
    current_user: auth.CurrentUser,
    dataset_name: str = Form(..., min_length=1, max_length=100),
    project_id: int = Form(..., gt=0),
    target_column: str | None = Form(None, max_length=100),
    file: UploadFile = File(...),
) -> models.Dataset:
    project = dependencies.get_owned_project(db, project_id, current_user)
    filepath, original_name, size_bytes, created_file = _save_upload(file)
    sha256 = filepath.stem

    try:
        dataframe = pd.read_csv(filepath)
        profile_data = compute_advanced_profile(dataframe, target_column)
        dataset = (
            db.query(models.Dataset)
            .filter(models.Dataset.project_id == project.id, models.Dataset.name == dataset_name.strip())
            .first()
        )
        if dataset is None:
            dataset = models.Dataset(name=dataset_name.strip(), project_id=project.id)
            db.add(dataset)
            db.flush()

        latest_version = (
            db.query(models.DatasetVersion.version)
            .filter(models.DatasetVersion.dataset_id == dataset.id)
            .order_by(models.DatasetVersion.version.desc())
            .first()
        )
        next_version = (latest_version[0] if latest_version else 0) + 1
        version = models.DatasetVersion(
            dataset_id=dataset.id,
            version=next_version,
            filename=filepath.name,
            original_name=original_name,
            filepath=str(filepath.resolve()),
            sha256=sha256,
            media_type=file.content_type or "text/csv",
            size_bytes=size_bytes,
            row_count=int(dataframe.shape[0]),
            column_count=int(dataframe.shape[1]),
            target_column=target_column,
        )
        db.add(version)
        db.flush()
        db.add(models.DatasetProfile(dataset_version_id=version.id, **profile_data))
        db.commit()
        db.refresh(dataset)
        return dataset
    except HTTPException:
        db.rollback()
        raise
    except (ValueError, pd.errors.ParserError) as exc:
        db.rollback()
        if created_file:
            filepath.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except IntegrityError as exc:
        db.rollback()
        if created_file:
            filepath.unlink(missing_ok=True)
        raise HTTPException(status_code=409, detail="Dataset version conflict; retry the upload") from exc
    except Exception as exc:
        db.rollback()
        if created_file:
            filepath.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Dataset processing failed") from exc


@router.get("/project/{project_id}", response_model=list[schemas.DatasetResponse])
def get_datasets(
    project_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> list[models.Dataset]:
    dependencies.get_owned_project(db, project_id, current_user)
    return (
        db.query(models.Dataset)
        .filter(models.Dataset.project_id == project_id)
        .order_by(models.Dataset.created_at.desc())
        .all()
    )


@router.get("/{dataset_id}", response_model=schemas.DatasetResponse)
def get_dataset(
    dataset_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Dataset:
    return dependencies.get_owned_dataset(db, dataset_id, current_user)
