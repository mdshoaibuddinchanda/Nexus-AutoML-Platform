"""Reusable ownership checks for every tenant-scoped endpoint."""

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from backend import models


def get_owned_workspace(db: Session, workspace_id: int, user: models.User) -> models.Workspace:
    workspace = (
        db.query(models.Workspace)
        .filter(models.Workspace.id == workspace_id, models.Workspace.owner_id == user.id)
        .first()
    )
    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    return workspace


def get_owned_project(db: Session, project_id: int, user: models.User) -> models.Project:
    project = (
        db.query(models.Project)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(models.Project.id == project_id, models.Workspace.owner_id == user.id)
        .first()
    )
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return project


def get_owned_dataset(db: Session, dataset_id: int, user: models.User) -> models.Dataset:
    dataset = (
        db.query(models.Dataset)
        .join(models.Project, models.Dataset.project_id == models.Project.id)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(models.Dataset.id == dataset_id, models.Workspace.owner_id == user.id)
        .first()
    )
    if dataset is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found")
    return dataset


def get_owned_dataset_version(db: Session, dataset_version_id: int, user: models.User) -> models.DatasetVersion:
    version = (
        db.query(models.DatasetVersion)
        .join(models.Dataset, models.DatasetVersion.dataset_id == models.Dataset.id)
        .join(models.Project, models.Dataset.project_id == models.Project.id)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(
            models.DatasetVersion.id == dataset_version_id,
            models.Workspace.owner_id == user.id,
        )
        .first()
    )
    if version is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset version not found")
    return version


def get_owned_experiment(db: Session, experiment_id: int, user: models.User) -> models.Experiment:
    experiment = (
        db.query(models.Experiment)
        .join(models.Project, models.Experiment.project_id == models.Project.id)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(models.Experiment.id == experiment_id, models.Workspace.owner_id == user.id)
        .first()
    )
    if experiment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Experiment not found")
    return experiment
