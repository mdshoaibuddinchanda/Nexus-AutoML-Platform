"""Private, tenant-scoped artifact metadata and downloads."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from backend import auth, dependencies, models, schemas
from backend.config import settings

router = APIRouter(prefix="/artifacts", tags=["artifacts"])


def _owned_artifact(db: Session, artifact_id: int, user: models.User) -> models.Artifact:
    artifact = (
        db.query(models.Artifact)
        .join(models.Experiment, models.Artifact.experiment_id == models.Experiment.id)
        .join(models.Project, models.Experiment.project_id == models.Project.id)
        .join(models.Workspace, models.Project.workspace_id == models.Workspace.id)
        .filter(models.Artifact.id == artifact_id, models.Workspace.owner_id == user.id)
        .first()
    )
    if artifact is None:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return artifact


@router.get("/experiment/{experiment_id}", response_model=list[schemas.ArtifactResponse])
def list_artifacts(
    experiment_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> list[schemas.ArtifactResponse]:
    dependencies.get_owned_experiment(db, experiment_id, current_user)
    artifacts = (
        db.query(models.Artifact)
        .filter(models.Artifact.experiment_id == experiment_id)
        .order_by(models.Artifact.created_at.desc())
        .all()
    )
    return [
        schemas.ArtifactResponse(
            id=artifact.id,
            type=artifact.type,
            filename=artifact.filename,
            content_type=artifact.content_type,
            size_bytes=artifact.size_bytes,
            hash=artifact.hash,
            version=artifact.version,
            created_at=artifact.created_at,
            download_url=f"{settings.API_V1_STR}/artifacts/{artifact.id}/download",
        )
        for artifact in artifacts
    ]


@router.get("/{artifact_id}/download")
def download_artifact(
    artifact_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> FileResponse:
    artifact = _owned_artifact(db, artifact_id, current_user)
    base_dir = settings.ARTIFACT_DIR.resolve()
    path = Path(artifact.uri).resolve()
    if base_dir not in path.parents or not path.is_file():
        raise HTTPException(status_code=404, detail="Artifact file not found")
    return FileResponse(path, media_type=artifact.content_type, filename=artifact.filename)
