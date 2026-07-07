from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from backend import schemas, models, database

router = APIRouter(prefix="/timeline", tags=["timeline"])

@router.get("/{experiment_id}", response_model=List[schemas.TaskLogResponse])
def get_timeline(experiment_id: int, db: Session = Depends(database.get_db)):
    return db.query(models.TaskLog).filter(
        models.TaskLog.experiment_id == experiment_id
    ).order_by(models.TaskLog.created_at.asc()).all()
