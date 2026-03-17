import os
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    """
    Centralized Configuration Management.
    Uses pydantic-settings to automatically pull variables from environment
    or the .env file with strict type validation.
    """
    
    # FastAPI / App Settings
    PROJECT_NAME: str = "AmaniLink Gateway"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"

    #  Database Configuration
    # Using postgres+asyncpg for true non-blocking database I/O
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/amanilink",
        validation_alias="DATABASE_URL"
    )

    # JWT & Security
    # In HealthTech, token rotation is a standard for mitigating session hijacking
    SECRET_KEY: str = Field(..., validation_alias="SECRET_KEY")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ROTATE_REFRESH_TOKENS: bool = True

    # Redis (Blacklist & Idempotency)
    REDIS_URL: Optional[str] = Field(
        default=None, 
        validation_alias="REDIS_URL"
    )

    # Pydantic v2 uses model_config instead of class Config
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        case_sensitive=True
    )

# Instantiate the settings object for use across the app
settings = Settings()