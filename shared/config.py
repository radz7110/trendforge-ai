"""TrendForge AI — Shared configuration using pydantic-settings.

Reads from environment variables and .env file.
"""

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- App ---
    app_env: Literal["development", "staging", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    # --- Database ---
    database_url: str = "sqlite+aiosqlite:///data/trendforge.db"

    @property
    def database_url_sync(self) -> str:
        """Synchronous database URL for Alembic migrations."""
        return self.database_url.replace("+aiosqlite", "").replace(
            "sqlite+aiosqlite", "sqlite"
        )

    # --- Object Storage ---
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_path: str = "data/files"
    s3_bucket: str = ""
    s3_region: str = "us-east-1"
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""

    # --- APIs ---
    reddit_client_id: str = ""
    reddit_client_secret: str = ""
    reddit_user_agent: str = "TrendForgeAI/0.1.0"
    openweathermap_api_key: str = ""

    # --- LLM ---
    openai_api_key: str = ""
    anthropic_api_key: str = ""

    # --- Scheduler ---
    scheduler_enabled: bool = True

    # --- Paths ---
    @property
    def project_root(self) -> Path:
        """Absolute path to the project root directory."""
        return Path(__file__).resolve().parent.parent

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def raw_data_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def processed_data_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def exports_dir(self) -> Path:
        return self.data_dir / "exports"


# Singleton settings instance
settings = Settings()
