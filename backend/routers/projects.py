"""Project endpoints scoped to the authenticated workspace owner."""

from fastapi import APIRouter, status

from backend import auth, dependencies, models, schemas

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=schemas.ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project: schemas.ProjectCreate,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Project:
    dependencies.get_owned_workspace(db, project.workspace_id, current_user)
    new_project = models.Project(name=project.name, workspace_id=project.workspace_id)
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return new_project


@router.get("/workspace/{workspace_id}", response_model=list[schemas.ProjectResponse])
def get_projects(
    workspace_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> list[models.Project]:
    dependencies.get_owned_workspace(db, workspace_id, current_user)
    return (
        db.query(models.Project)
        .filter(models.Project.workspace_id == workspace_id)
        .order_by(models.Project.created_at.desc())
        .all()
    )


@router.get("/{project_id}", response_model=schemas.ProjectResponse)
def get_project(
    project_id: int,
    db: auth.DbSession,
    current_user: auth.CurrentUser,
) -> models.Project:
    return dependencies.get_owned_project(db, project_id, current_user)
