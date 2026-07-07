from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from backend import schemas, models, auth, database
from backend.worker import task_validate_data, task_engineer_features, task_cross_validate_and_search
from backend.events import bus, ExperimentStarted
from celery import chain
import threading
from backend.worker import celery_app

router = APIRouter(prefix="/experiments", tags=["experiments"])

@router.post("/run", response_model=schemas.ExperimentResponse, status_code=status.HTTP_201_CREATED)
def run_experiment(
    req: schemas.ExperimentRunRequest, 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    dv = db.query(models.DatasetVersion).filter(models.DatasetVersion.id == req.dataset_version_id).first()
    if not dv:
        raise HTTPException(status_code=404, detail="Dataset version not found")
        
    exp = models.Experiment(
        name=req.name, project_id=req.project_id,
        dataset_version_id=req.dataset_version_id, target_column=req.target_column,
        state=models.ExperimentState.CREATED
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    
    pipeline_ids = []
    for algo in req.algorithms:
        p = models.Pipeline(experiment_id=exp.id, algorithm_name=algo)
        db.add(p)
        db.commit()
        db.refresh(p)
        pipeline_ids.append(p.id)
        
    workflow = chain(
        task_validate_data.s(experiment_id=exp.id, pipeline_ids=pipeline_ids),
        task_engineer_features.s(),
        task_cross_validate_and_search.s()
    )
    
    celery_app.conf.task_always_eager = True
    def _run_eager():
        workflow.apply_async()
    threading.Thread(target=_run_eager).start()
    
    task_res = workflow  # Mock ID for UI compatibility

    
    exp.celery_chain_id = "thread-eager-execution"
    exp.state = models.ExperimentState.QUEUED
    db.commit()
    db.refresh(exp)
    
    bus.publish(ExperimentStarted(experiment_id=exp.id, algorithms=req.algorithms))
    
    return exp

@router.get("", response_model=List[schemas.ExperimentResponse])
def list_experiments(
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    exps = db.query(models.Experiment).order_by(models.Experiment.id.asc()).all()
    return exps

@router.get("/{experiment_id}", response_model=schemas.ExperimentResponse)
def get_experiment_status(
    experiment_id: int,
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    exp = db.query(models.Experiment).filter(models.Experiment.id == experiment_id).first()
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return exp
