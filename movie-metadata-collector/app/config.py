"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings. Secrets are intentionally excluded from repr output."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "Movie Metadata Collector"
    app_env: str = "development"
    log_level: str = "INFO"
    tmdb_read_access_token: str | None = Field(default=None, repr=False)
    tmdb_base_url: str = "https://api.themoviedb.org/3"
    tmdb_image_base_url: str = "https://image.tmdb.org/t/p"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    database_url: str = "sqlite:///./data/movie_metadata.db"
    tmdb_timeout_seconds: float = 10.0
    tmdb_max_retries: int = 3
    tmdb_backoff_seconds: float = 0.5


@lru_cache
def get_settings() -> Settings:
    """Return one cached settings instance per process."""

    return Settings()
