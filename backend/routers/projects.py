from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend import schemas, models, auth, database

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("/", response_model=schemas.ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(
    project: schemas.ProjectCreate, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    workspace = db.query(models.Workspace).filter(models.Workspace.id == project.workspace_id).first()
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized or Workspace not found")
        
    new_project = models.Project(name=project.name, workspace_id=project.workspace_id)
    db.add(new_project)
    db.commit()
    db.refresh(new_project)
    return new_project

@router.get("/workspace/{workspace_id}", response_model=List[schemas.ProjectResponse])
def get_projects(
    workspace_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    workspace = db.query(models.Workspace).filter(models.Workspace.id == workspace_id).first()
    if not workspace or workspace.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized or Workspace not found")
        
    return db.query(models.Project).filter(models.Project.workspace_id == workspace_id).all()
