import enum

from sqlalchemy import JSON, Column, DateTime, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from .database import Base


class ExperimentState(str, enum.Enum):
    CREATED = "CREATED"
    DATA_VALIDATION = "DATA_VALIDATION"
    FEATURE_ENGINEERING = "FEATURE_ENGINEERING"
    QUEUED = "QUEUED"
    TRAINING = "TRAINING"
    CROSS_VALIDATION = "CROSS_VALIDATION"
    HYPERPARAMETER_SEARCH = "HYPERPARAMETER_SEARCH"
    EVALUATION = "EVALUATION"
    EXPLAINABILITY = "EXPLAINABILITY"
    STATISTICAL_TESTING = "STATISTICAL_TESTING"
    REPORT_GENERATION = "REPORT_GENERATION"
    MODEL_REGISTRY = "MODEL_REGISTRY"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspaces = relationship("Workspace", back_populates="owner")


class Workspace(Base):
    __tablename__ = "workspaces"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="workspaces")
    projects = relationship("Project", back_populates="workspace")


class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    workspace_id = Column(Integer, ForeignKey("workspaces.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    workspace = relationship("Workspace", back_populates="projects")
    datasets = relationship("Dataset", back_populates="project")
    experiments = relationship("Experiment", back_populates="project")


class Dataset(Base):
    __tablename__ = "datasets"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    project = relationship("Project", back_populates="datasets")
    versions = relationship("DatasetVersion", back_populates="dataset")


class DatasetVersion(Base):
    __tablename__ = "dataset_versions"
    id = Column(Integer, primary_key=True, index=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id"), nullable=False)
    version = Column(Integer, nullable=False, default=1)

    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), nullable=False)
    filepath = Column(String(500), nullable=False)
    size_bytes = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    dataset = relationship("Dataset", back_populates="versions")
    profile = relationship("DatasetProfile", back_populates="dataset_version", uselist=False)


class DatasetProfile(Base):
    __tablename__ = "dataset_profiles"
    id = Column(Integer, primary_key=True, index=True)
    dataset_version_id = Column(
        Integer, ForeignKey("dataset_versions.id"), unique=True, nullable=False
    )

    # Categorized JSON blocks for advanced profiling
    general_stats = Column(JSON, nullable=True)  # rows, cols, size, memory
    schema_stats = Column(JSON, nullable=True)  # num, cat, bool counts
    quality_stats = Column(JSON, nullable=True)  # missing %, duplicates, high cardinality
    target_stats = Column(JSON, nullable=True)  # class balance, entropy
    descriptive_stats = Column(JSON, nullable=True)  # mean, skew, kurtosis per column
    warnings = Column(JSON, nullable=True)  # leakages, IDs

    dataset_version = relationship("DatasetVersion", back_populates="profile")


# Execution Engine Hierarchy


class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    dataset_version_id = Column(Integer, ForeignKey("dataset_versions.id"), nullable=False)
    target_column = Column(String(100), nullable=False)

    state = Column(Enum(ExperimentState), default=ExperimentState.CREATED)
    celery_chain_id = Column(String(100), nullable=True)  # ID of the root task graph

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="experiments")
    pipelines = relationship("Pipeline", back_populates="experiment")


class Pipeline(Base):
    __tablename__ = "pipelines"
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    algorithm_name = Column(String(100), nullable=False)  # e.g., 'XGBoost', 'LightGBM'
    preprocessing_steps = Column(JSON, nullable=True)

    experiment = relationship("Experiment", back_populates="pipelines")
    runs = relationship("Run", back_populates="pipeline")


class Run(Base):
    __tablename__ = "runs"
    id = Column(Integer, primary_key=True, index=True)
    pipeline_id = Column(Integer, ForeignKey("pipelines.id"), nullable=False)
    hyperparameters = Column(JSON, nullable=False)

    # Aggregate metrics across all folds
    mean_accuracy = Column(Float, nullable=True)
    mean_f1 = Column(Float, nullable=True)

    mlflow_run_id = Column(String(100), nullable=True)

    pipeline = relationship("Pipeline", back_populates="runs")
    folds = relationship("Fold", back_populates="run")


class Fold(Base):
    __tablename__ = "folds"
    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(Integer, ForeignKey("runs.id"), nullable=False)
    fold_index = Column(Integer, nullable=False)
    metrics = Column(JSON, nullable=True)

    run = relationship("Run", back_populates="folds")


# Workflow Engine & Caching


class TaskLog(Base):
    __tablename__ = "task_logs"
    id = Column(Integer, primary_key=True, index=True)
    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=False)
    celery_task_id = Column(String(100), nullable=True, index=True)

    name = Column(String(100), nullable=False)  # e.g. "task_train_pipeline_fold"
    status = Column(String(50), nullable=False, default="PENDING")

    retry_count = Column(Integer, default=0)
    duration_sec = Column(Float, nullable=True)
    memory_peak_mb = Column(Float, nullable=True)

    logs = Column(JSON, nullable=True)
    artifacts = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    experiment = relationship("Experiment")


class FeatureCache(Base):
    __tablename__ = "feature_cache"
    id = Column(Integer, primary_key=True, index=True)
    dataset_hash = Column(String(128), unique=True, index=True, nullable=False)

    filepath = Column(String(500), nullable=False)
    size_bytes = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Artifact(Base):
    __tablename__ = "artifacts"
    id = Column(Integer, primary_key=True, index=True)
    type = Column(String(50), nullable=False)  # e.g. "model", "shap_plot", "pdf"
    uri = Column(String(500), nullable=False)
    hash = Column(String(128), nullable=False)
    version = Column(Integer, default=1)

    experiment_id = Column(Integer, ForeignKey("experiments.id"), nullable=True)
    pipeline_id = Column(Integer, ForeignKey("pipelines.id"), nullable=True)
    run_id = Column(Integer, ForeignKey("runs.id"), nullable=True)
    fold_id = Column(Integer, ForeignKey("folds.id"), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
