"""Application settings.

This file loads environment variables from .env and exposes typed settings
used by the rest of the app.
"""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Centralized Configuration Management.
    Uses pydantic-settings to automatically pull variables from environment
    or the .env file with strict type validation.
    """

    PROJECT_NAME: str = "AmaniLink Gateway"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"

    DATABASE_URL: str = Field(
        validation_alias="DATABASE_URL",
    )

    SECRET_KEY: str = Field(..., validation_alias="SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ROTATE_REFRESH_TOKENS: bool = True

    REDIS_URL: Optional[str] = Field(
        default=None,
        validation_alias="REDIS_URL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )


settings = Settings()
