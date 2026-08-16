"""Authenticated model catalog used by the web application."""

from fastapi import APIRouter

from backend import auth, schemas
from backend.algorithms import ALGORITHM_CATALOG

router = APIRouter(prefix="/models", tags=["models"])


@router.get("", response_model=list[schemas.AlgorithmResponse])
def list_models(_: auth.CurrentUser) -> list[schemas.AlgorithmResponse]:
    return [schemas.AlgorithmResponse(name=name, **details) for name, details in ALGORITHM_CATALOG.items()]
