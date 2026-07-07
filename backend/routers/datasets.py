import os
import uuid
import shutil
import math
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List

from backend import schemas, models, auth, database
from backend.config import settings

router = APIRouter(prefix="/datasets", tags=["datasets"])

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

def compute_advanced_profile(df: pd.DataFrame, target_column: str = None) -> dict:
    profile = {
        "general_stats": {},
        "schema_stats": {"numeric": 0, "categorical": 0, "datetime": 0, "boolean": 0},
        "quality_stats": {"missing_pct": 0, "duplicates": 0, "constant_columns": [], "near_constant": [], "high_cardinality": []},
        "target_stats": {},
        "descriptive_stats": {},
        "warnings": []
    }
    
    rows, cols = df.shape
    profile["general_stats"] = {
        "rows": rows, "columns": cols,
        "memory_usage_mb": float(df.memory_usage(deep=True).sum() / (1024 * 1024))
    }
    
    total_cells = rows * cols
    missing_cells = int(df.isna().sum().sum())
    profile["quality_stats"]["duplicates"] = int(df.duplicated().sum())
    profile["quality_stats"]["missing_pct"] = float(missing_cells / total_cells * 100) if total_cells > 0 else 0
        
    for col in df.columns:
        dtype = df[col].dtype
        if pd.api.types.is_bool_dtype(dtype): profile["schema_stats"]["boolean"] += 1
        elif pd.api.types.is_numeric_dtype(dtype): profile["schema_stats"]["numeric"] += 1
        elif pd.api.types.is_datetime64_any_dtype(dtype): profile["schema_stats"]["datetime"] += 1
        else: profile["schema_stats"]["categorical"] += 1
            
        unique_count = df[col].nunique()
        if unique_count == 1: profile["quality_stats"]["constant_columns"].append(col)
        elif unique_count == rows and rows > 100: profile["quality_stats"]["high_cardinality"].append(col)
            
        if pd.api.types.is_numeric_dtype(dtype):
            desc = df[col].describe()
            skew = float(df[col].skew()) if not pd.isna(df[col].skew()) else None
            kurt = float(df[col].kurtosis()) if not pd.isna(df[col].kurtosis()) else None
            def clean_float(val): return float(val) if not pd.isna(val) and not math.isinf(val) else None
            profile["descriptive_stats"][col] = {
                "mean": clean_float(desc.get("mean")), "median": clean_float(df[col].median()),
                "std": clean_float(desc.get("std")), "skew": skew, "kurtosis": kurt
            }
            
    if target_column and target_column in df.columns:
        val_counts = df[target_column].value_counts(normalize=True).to_dict()
        profile["target_stats"]["class_balance"] = {str(k): float(v) for k, v in val_counts.items()}
        
    return profile

@router.post("/", response_model=schemas.DatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    dataset_name: str = Form(...),
    project_id: int = Form(...),
    target_column: str = Form(None),
    file: UploadFile = File(...), 
    db: Session = Depends(database.get_db),
    current_user: models.User = Depends(auth.get_current_active_user)
):
    project = db.query(models.Project).filter(models.Project.id == project_id).first()
    if not project: raise HTTPException(status_code=404, detail="Project not found")

    unique_filename = f"{uuid.uuid4()}_{file.filename}"
    filepath = os.path.join(settings.UPLOAD_DIR, unique_filename)
    with open(filepath, "wb") as buffer: shutil.copyfileobj(file.file, buffer)
        
    try:
        df = pd.read_csv(filepath)
        prof_data = compute_advanced_profile(df, target_column)
    except Exception as e:
        prof_data = {"general_stats": {}, "schema_stats": {}, "quality_stats": {}, "target_stats": {}, "descriptive_stats": {}, "warnings": []}

    dataset = db.query(models.Dataset).filter(models.Dataset.name == dataset_name, models.Dataset.project_id == project.id).first()
    if not dataset:
        dataset = models.Dataset(name=dataset_name, project_id=project.id)
        db.add(dataset)
        db.commit()
        db.refresh(dataset)
        
    version = models.DatasetVersion(
        dataset_id=dataset.id, version=len(dataset.versions) + 1,
        filename=unique_filename, original_name=file.filename,
        filepath=filepath, size_bytes=os.path.getsize(filepath)
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    
    profile = models.DatasetProfile(
        dataset_version_id=version.id,
        **prof_data
    )
    db.add(profile)
    db.commit()
    db.refresh(dataset) 
    
    return dataset

@router.get("/project/{project_id}", response_model=List[schemas.DatasetResponse])
def get_datasets(project_id: int, db: Session = Depends(database.get_db), current_user: models.User = Depends(auth.get_current_active_user)):
    return db.query(models.Dataset).filter(models.Dataset.project_id == project_id).all()
