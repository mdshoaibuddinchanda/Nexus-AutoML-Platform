"""Application configuration.

All deployment-sensitive values are read from the environment.  Development has
safe local defaults, while production refuses to start with an insecure secret
or a wildcard CORS policy.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "Nexus AutoML Platform"
    VERSION: str = "2.0.0"
    API_V1_STR: str = "/api/v1"
    ENVIRONMENT: str = "development"
    APP_DEBUG: bool = Field(
        default=False,
        validation_alias=AliasChoices("NEXUS_DEBUG", "APP_DEBUG"),
    )

    # Security.  This value is deliberately development-only; production must
    # provide a secret through the environment or a secret manager.
    SECRET_KEY: str = "dev-only-change-this-secret-before-production-32-chars"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    PASSWORD_MIN_LENGTH: int = 12
    TRUSTED_HOSTS: str = "localhost,127.0.0.1"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database and storage.
    DATABASE_URL: str = "sqlite:///./nexus.db"
    UPLOAD_DIR: Path = Path("./datasets_storage")
    ARTIFACT_DIR: Path = Path("./artifacts_storage")
    MAX_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024

    # Worker and experiment tracking.
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    TASK_ALWAYS_EAGER: bool = True
    MLFLOW_TRACKING_URI: str = "file:./mlruns"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=True,
    )

    @field_validator("SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("SECRET_KEY must contain at least 32 characters")
        return value

    @field_validator("MAX_UPLOAD_SIZE_BYTES")
    @classmethod
    def validate_upload_size(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("MAX_UPLOAD_SIZE_BYTES must be positive")
        return value

    @model_validator(mode="after")
    def validate_production_settings(self) -> "Settings":
        if self.ENVIRONMENT.lower() in {"production", "prod"}:
            if self.SECRET_KEY.startswith("dev-only"):
                raise ValueError("A production SECRET_KEY must be supplied")
            if "*" in self.CORS_ORIGINS:
                raise ValueError("Wildcard CORS is not permitted in production")
            self.APP_DEBUG = False
            self.TASK_ALWAYS_EAGER = False
        return self

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def trusted_hosts(self) -> list[str]:
        return [host.strip() for host in self.TRUSTED_HOSTS.split(",") if host.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
