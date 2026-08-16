"""Experiment lifecycle endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from backend import auth, dependencies, models, schemas
from backend.algorithms import SUPPORTED_ALGORITHMS
from backend.config import settings
from backend.worker import celery_app, run_experiment_task

router = APIRouter(prefix="/experiments", tags=["experiments"])


@router.post("/run", response_model=schemas.ExperimentResponse, status_code=status.HTTP_202_ACCEPTED)
def run_experiment(
    req: schemas.ExperimentRunRequest,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Experiment:
    project = dependencies.get_owned_project(db, req.project_id, current_user)
    dataset_version = dependencies.get_owned_dataset_version(db, req.dataset_version_id, current_user)
    if dataset_version.dataset.project_id != project.id:
        raise HTTPException(status_code=400, detail="Dataset version does not belong to project")
    unsupported = sorted(set(req.algorithms) - SUPPORTED_ALGORITHMS)
    if unsupported:
        raise HTTPException(
            status_code=422,
            detail={"message": "Unsupported algorithm", "algorithms": unsupported},
        )
    if dataset_version.target_column and dataset_version.target_column != req.target_column:
        raise HTTPException(status_code=400, detail="Target column does not match dataset version")

    experiment = models.Experiment(
        name=req.name.strip(),
        project_id=project.id,
        dataset_version_id=dataset_version.id,
        target_column=req.target_column.strip(),
        state=models.ExperimentState.QUEUED,
    )
    db.add(experiment)
    db.flush()
    for algorithm in req.algorithms:
        experiment.pipelines.append(models.Pipeline(algorithm_name=algorithm))
    db.commit()
    db.refresh(experiment)

    try:
        result = run_experiment_task.delay(experiment.id, req.random_seed)
        experiment.celery_task_id = result.id
        db.commit()
        db.refresh(experiment)
    except Exception as exc:
        experiment.state = models.ExperimentState.FAILED
        experiment.error_message = "Experiment could not be queued"
        db.commit()
        raise HTTPException(status_code=503, detail="Experiment worker is unavailable") from exc
    return experiment


@router.get("", response_model=list[schemas.ExperimentResponse])
def list_experiments(
    db: auth.DbSession,
    current_user: auth.CurrentUser,
    project_id: int | None = None,
) -> list[models.Experiment]:
    query = (
        db.query(models.Experiment)
        .join(models.Project, models.Experiment.project_id == models.Project.id)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(models.Workspace.owner_id == current_user.id)
    )
    if project_id is not None:
        query = query.filter(models.Experiment.project_id == project_id)
    return query.order_by(models.Experiment.created_at.desc()).limit(100).all()


@router.get("/{experiment_id}", response_model=schemas.ExperimentResponse)
def get_experiment_status(
    experiment_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Experiment:
    return dependencies.get_owned_experiment(db, experiment_id, current_user)


@router.post("/{experiment_id}/cancel", response_model=schemas.ExperimentResponse)
def cancel_experiment(
    experiment_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Experiment:
    experiment = dependencies.get_owned_experiment(db, experiment_id, current_user)
    if experiment.state in {
        models.ExperimentState.COMPLETED,
        models.ExperimentState.FAILED,
        models.ExperimentState.CANCELLED,
    }:
        return experiment
    if experiment.celery_task_id and not settings.TASK_ALWAYS_EAGER:
        celery_app.control.revoke(experiment.celery_task_id, terminate=True)
    experiment.state = models.ExperimentState.CANCELLED
    experiment.completed_at = None
    db.commit()
    db.refresh(experiment)
    return experiment
