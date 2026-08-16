"""Authenticated experiment timeline endpoint."""

from fastapi import APIRouter

from backend import auth, dependencies, models, schemas

router = APIRouter(prefix="/timeline", tags=["timeline"])


@router.get("/{experiment_id}", response_model=list[schemas.TaskLogResponse])
def get_timeline(
    experiment_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> list[models.TaskLog]:
    experiment = dependencies.get_owned_experiment(db, experiment_id, current_user)
    return (
        db.query(models.TaskLog)
        .filter(models.TaskLog.experiment_id == experiment.id)
        .order_by(models.TaskLog.created_at.asc())
        .all()
    )
