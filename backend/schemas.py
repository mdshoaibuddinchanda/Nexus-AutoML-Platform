"""Validated API contracts shared by the backend and frontend."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .models import ExperimentState


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")


class UserBase(APIModel):
    username: str = Field(min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()


class UserCreate(UserBase):
    password: str = Field(min_length=12, max_length=128)


class UserResponse(UserBase):
    id: int
    is_active: bool
    is_admin: bool
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class WorkspaceCreate(APIModel):
    name: str = Field(min_length=1, max_length=100)


class WorkspaceResponse(WorkspaceCreate):
    id: int
    owner_id: int
    created_at: datetime


class ProjectCreate(APIModel):
    name: str = Field(min_length=1, max_length=100)
    workspace_id: int = Field(gt=0)


class ProjectResponse(ProjectCreate):
    id: int
    created_at: datetime


class DatasetProfileResponse(APIModel):
    id: int
    general_stats: dict[str, Any] | None = None
    schema_stats: dict[str, Any] | None = None
    quality_stats: dict[str, Any] | None = None
    target_stats: dict[str, Any] | None = None
    descriptive_stats: dict[str, Any] | None = None
    warnings: list[Any] | None = None


class DatasetVersionResponse(APIModel):
    id: int
    version: int
    original_name: str
    sha256: str
    media_type: str
    size_bytes: int
    row_count: int | None = None
    column_count: int | None = None
    target_column: str | None = None
    created_at: datetime
    profile: DatasetProfileResponse | None = None


class DatasetResponse(APIModel):
    id: int
    name: str
    project_id: int
    created_at: datetime
    versions: list[DatasetVersionResponse] = Field(default_factory=list)


class FoldResponse(APIModel):
    id: int
    fold_index: int
    metrics: dict[str, Any] | None = None


class RunResponse(APIModel):
    id: int
    hyperparameters: dict[str, Any]
    status: str
    mean_accuracy: float | None = None
    mean_f1: float | None = None
    metrics: dict[str, Any] | None = None
    mlflow_run_id: str | None = None
    created_at: datetime
    completed_at: datetime | None = None
    folds: list[FoldResponse] = Field(default_factory=list)


class PipelineResponse(APIModel):
    id: int
    algorithm_name: str
    preprocessing_steps: dict[str, Any] | None = None
    runs: list[RunResponse] = Field(default_factory=list)


class TaskLogResponse(APIModel):
    id: int
    name: str
    status: str
    retry_count: int
    duration_sec: float | None = None
    memory_peak_mb: float | None = None
    logs: dict[str, Any] | None = None
    artifacts: list[Any] | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None


class ArtifactResponse(APIModel):
    id: int
    type: str
    filename: str
    content_type: str
    size_bytes: int
    hash: str
    version: int
    created_at: datetime
    download_url: str


class AlgorithmResponse(APIModel):
    name: str
    display_name: str
    family: str
    description: str
    default_parameters: dict[str, Any]


class ExperimentResponse(APIModel):
    id: int
    name: str
    project_id: int
    dataset_version_id: int
    target_column: str
    state: ExperimentState
    celery_task_id: str | None = None
    error_message: str | None = None
    best_run_id: int | None = None
    created_at: datetime
    completed_at: datetime | None = None
    pipelines: list[PipelineResponse] = Field(default_factory=list)
    task_logs: list[TaskLogResponse] = Field(default_factory=list)


class ExperimentRunRequest(APIModel):
    name: str = Field(min_length=1, max_length=100)
    project_id: int = Field(gt=0)
    dataset_version_id: int = Field(gt=0)
    target_column: str = Field(min_length=1, max_length=100, pattern=r"^[\w .-]+$")
    algorithms: list[str] = Field(min_length=1, max_length=12)
    random_seed: int = Field(default=42, ge=0, le=2**32 - 1)

    @field_validator("algorithms")
    @classmethod
    def normalize_algorithms(cls, values: list[str]) -> list[str]:
        normalized = list(dict.fromkeys(value.strip() for value in values if value.strip()))
        if not normalized:
            raise ValueError("At least one algorithm is required")
        return normalized
