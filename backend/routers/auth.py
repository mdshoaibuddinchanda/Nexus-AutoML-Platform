"""Registration, login, and current-user endpoints."""

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError

from backend import auth, models, schemas
from backend.config import settings

router = APIRouter(prefix="/auth", tags=["auth"])


def _authenticate(db: auth.DbSession, username: str, password: str) -> models.User:
    user = db.query(models.User).filter(models.User.username == username.strip().lower()).first()
    if user is None or not auth.verify_password(password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: schemas.UserCreate, db: auth.DbSession) -> models.User:
    if db.query(models.User).filter(models.User.username == user.username).first():
        raise HTTPException(status_code=409, detail="Username already registered")

    new_user = models.User(
        username=user.username,
        hashed_password=auth.get_password_hash(user.password),
    )
    db.add(new_user)
    try:
        db.flush()
        workspace = models.Workspace(name="My Workspace", owner_id=new_user.id)
        db.add(workspace)
        db.flush()
        db.add(models.Project(name="My Project", workspace_id=workspace.id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Username already registered") from exc
    db.refresh(new_user)
    return new_user


@router.post("/token", response_model=schemas.Token)
def login(
    db: auth.DbSession,
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> schemas.Token:
    user = _authenticate(db, form_data.username, form_data.password)
    token = auth.create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return schemas.Token(access_token=token)


@router.post("/session", response_model=schemas.UserResponse)
def create_browser_session(
    response: Response,
    db: auth.DbSession,
    form_data: OAuth2PasswordRequestForm = Depends(),
) -> models.User:
    user = _authenticate(db, form_data.username, form_data.password)
    token = auth.create_access_token(
        data={"sub": user.username},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    response.set_cookie(
        key="nexus_access_token",
        value=token,
        max_age=auth.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.ENVIRONMENT.lower() in {"production", "prod"},
        samesite="lax",
        path="/",
    )
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    response.delete_cookie("nexus_access_token", path="/")


@router.post("/session/refresh", response_model=schemas.UserResponse)
def refresh_browser_session(response: Response, current_user: auth.CurrentUser) -> models.User:
    """Renew an authenticated browser cookie without exposing the token."""

    token = auth.create_access_token(
        data={"sub": current_user.username},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    response.set_cookie(
        key="nexus_access_token",
        value=token,
        max_age=auth.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        httponly=True,
        secure=settings.ENVIRONMENT.lower() in {"production", "prod"},
        samesite="lax",
        path="/",
    )
    return current_user


@router.get("/me", response_model=schemas.UserResponse)
def current_user(current_user: auth.CurrentUser) -> models.User:
    return current_user
