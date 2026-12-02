"""Application settings and environment configuration."""
from pathlib import Path
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env"), ".env"],
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "CodeGuardian AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # CORS configuration
    ALLOWED_ORIGINS: Union[str, List[str]] = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173"

    @field_validator("ALLOWED_ORIGINS", mode="after")
    def parse_allowed_origins(cls, value: Union[str, List[str]]) -> List[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    # MongoDB Database
    MONGODB_URI: str = "mongodb://localhost:27017"
    MONGODB_DB_NAME: str = "codeguardian_ai"

    # Security & JWT
    JWT_SECRET_KEY: str = "codeguardian_super_secret_jwt_key_for_dev_viva_2026_cse"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # AI Configuration (Google Gemini)
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"

    # GitHub OAuth & Repository Integration
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost:5173/github/callback"
    GITHUB_TOKEN_ENCRYPTION_KEY: str = ""

    # Repository Scan Guardrails (Protection against oversized/malicious repositories)
    MAX_REPO_FILES: int = 120
    MAX_REPO_FILE_SIZE_BYTES: int = 250_000
    MAX_REPO_TOTAL_BYTES: int = 12_000_000

    # Optional External Static Analyzer Binary Overrides
    PMD_PATH: str = ""
    SPOTBUGS_PATH: str = ""
    CPPCHECK_PATH: str = ""
    CLANG_TIDY_PATH: str = ""
    ESLINT_PATH: str = ""

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60


settings = Settings()
