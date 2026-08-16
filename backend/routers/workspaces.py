"""Workspace endpoints."""

from fastapi import APIRouter, status

from backend import auth, dependencies, models, schemas

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("", response_model=schemas.WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    workspace: schemas.WorkspaceCreate,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Workspace:
    new_workspace = models.Workspace(name=workspace.name, owner_id=current_user.id)
    db.add(new_workspace)
    db.commit()
    db.refresh(new_workspace)
    return new_workspace


@router.get("", response_model=list[schemas.WorkspaceResponse])
def get_workspaces(db: auth.DbSession, current_user: auth.CurrentUser) -> list[models.Workspace]:
    return (
        db.query(models.Workspace)
        .filter(models.Workspace.owner_id == current_user.id)
        .order_by(models.Workspace.created_at.desc())
        .all()
    )


@router.get("/{workspace_id}", response_model=schemas.WorkspaceResponse)
def get_workspace(
    workspace_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Workspace:
    return dependencies.get_owned_workspace(db, workspace_id, current_user)
