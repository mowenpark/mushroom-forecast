"""Application configuration using Pydantic settings."""

from typing import List, Optional
from pydantic import AnyHttpUrl, Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Application
    APP_NAME: str = "mushroom-forecast"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # API
    API_V1_PREFIX: str = "/api/v1"
    BACKEND_CORS_ORIGINS: List[AnyHttpUrl] = []

    @field_validator("BACKEND_CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            import json
            return json.loads(v)
        return v

    # Database
    DATABASE_URL: PostgresDsn
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis Cache
    REDIS_URL: Optional[RedisDsn] = None
    CACHE_TTL_SECONDS: int = 3600
    CACHE_ENABLED: bool = True

    # External APIs
    INATURALIST_API_URL: AnyHttpUrl = "https://api.inaturalist.org/v1"
    INATURALIST_RATE_LIMIT_PER_MINUTE: int = 60
    GBIF_API_URL: AnyHttpUrl = "https://api.gbif.org/v1"
    GBIF_RATE_LIMIT_PER_MINUTE: int = 100
    OPEN_METEO_API_URL: AnyHttpUrl = "https://api.open-meteo.com/v1"

    # ML Model
    MODEL_PATH: str = "./models"
    MODEL_CACHE_SIZE: int = 2
    ENABLE_GPU: bool = False

    # Data retention
    OBSERVATION_RETENTION_YEARS: int = 5
    WEATHER_DATA_AGGREGATION: str = "daily"

    # AWS (optional, for production)
    AWS_REGION: Optional[str] = None
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    ECR_REPOSITORY: Optional[str] = None
    ECS_CLUSTER: Optional[str] = None
    ECS_SERVICE: Optional[str] = None

    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.ENVIRONMENT.lower() == "production"


# Global settings instance
settings = Settings()
