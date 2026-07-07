from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict

from .models import ExperimentState


class UserBase(BaseModel):
    username: str


class UserCreate(UserBase):
    password: str


class UserResponse(UserBase):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str


class WorkspaceCreate(BaseModel):
    name: str


class WorkspaceResponse(WorkspaceCreate):
    id: int
    owner_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class ProjectCreate(BaseModel):
    name: str
    workspace_id: int


class ProjectResponse(ProjectCreate):
    id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class DatasetProfileResponse(BaseModel):
    id: int
    general_stats: Optional[Dict[str, Any]]
    schema_stats: Optional[Dict[str, Any]]
    quality_stats: Optional[Dict[str, Any]]
    target_stats: Optional[Dict[str, Any]]
    descriptive_stats: Optional[Dict[str, Any]]
    warnings: Optional[List[Any]]
    model_config = ConfigDict(from_attributes=True)


class DatasetVersionResponse(BaseModel):
    id: int
    version: int
    original_name: str
    size_bytes: int
    created_at: datetime
    profile: Optional[DatasetProfileResponse]
    model_config = ConfigDict(from_attributes=True)


class DatasetResponse(BaseModel):
    id: int
    name: str
    project_id: int
    created_at: datetime
    versions: List[DatasetVersionResponse] = []
    model_config = ConfigDict(from_attributes=True)


# Execution Engine Schemas


class FoldResponse(BaseModel):
    id: int
    fold_index: int
    metrics: Optional[Dict[str, Any]]
    model_config = ConfigDict(from_attributes=True)


class RunResponse(BaseModel):
    id: int
    hyperparameters: Dict[str, Any]
    mean_accuracy: Optional[float]
    mean_f1: Optional[float]
    mlflow_run_id: Optional[str]
    folds: List[FoldResponse] = []
    model_config = ConfigDict(from_attributes=True)


class PipelineResponse(BaseModel):
    id: int
    algorithm_name: str
    preprocessing_steps: Optional[Dict[str, Any]]
    runs: List[RunResponse] = []
    model_config = ConfigDict(from_attributes=True)


class TaskLogResponse(BaseModel):
    id: int
    name: str
    status: str
    retry_count: int
    duration_sec: Optional[float]
    memory_peak_mb: Optional[float]
    logs: Optional[Dict[str, Any]]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    model_config = ConfigDict(from_attributes=True)


class ExperimentResponse(BaseModel):
    id: int
    name: str
    project_id: int
    dataset_version_id: int
    target_column: str
    state: ExperimentState
    created_at: datetime
    completed_at: Optional[datetime]
    pipelines: List[PipelineResponse] = []
    task_logs: List[TaskLogResponse] = []
    model_config = ConfigDict(from_attributes=True)


class ExperimentRunRequest(BaseModel):
    name: str
    project_id: int
    dataset_version_id: int
    target_column: str
    algorithms: List[str]  # e.g. ["XGBoost", "RandomForest"]
