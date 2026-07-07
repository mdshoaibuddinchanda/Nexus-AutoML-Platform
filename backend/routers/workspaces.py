from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend import schemas, models, auth, database

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

@router.post("/", response_model=schemas.WorkspaceResponse, status_code=status.HTTP_201_CREATED)
def create_workspace(
    workspace: schemas.WorkspaceCreate, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    new_workspace = models.Workspace(name=workspace.name, owner_id=current_user.id)
    db.add(new_workspace)
    db.commit()
    db.refresh(new_workspace)
    return new_workspace

@router.get("/", response_model=List[schemas.WorkspaceResponse])
def get_workspaces(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    return db.query(models.Workspace).filter(models.Workspace.owner_id == current_user.id).all()
