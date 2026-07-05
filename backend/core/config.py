from __future__ import annotations

from typing import Literal
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_VERSION = "0.1.0"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="baby_", env_file=".env", extra="ignore")

    # Runtime
    host: str = "127.0.0.1"
    port: int = 8000
    env: Literal["dev", "prod"] = "dev"
    debug: bool = False
    log_level: str = "INFO"
    version: str = APP_VERSION

    # Metrics
    refresh_interval: float = 1.0

    # Telemetry (historical storage)
    telemetry_interval: float = 5.0   # seconds between stored samples
    retention_days: int = 30           # days of raw samples to keep
    data_dir: str = "~/.baby"         # directory for telemetry.db

    # CORS — comma-separated origins accepted from env.
    # tauri://localhost is required for the packaged native app (Tauri v2).
    # http://localhost:5173 covers the Vite dev server.
    allowed_origins: list[str] = [
        "http://localhost:5173",
        "tauri://localhost",
        "https://tauri.localhost",
    ]

    # AI providers
    ai_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    lmstudio_base_url: str = "http://localhost:1234"

    # Developer environment scan
    git_scan_paths: list[str] = [
        "~/Projects",
        "~/Developer",
        "~/dev",
        "~/src",
        "~/code",
        "~/workspace",
    ]

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def _parse_origins(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v  # type: ignore[return-value]

    @field_validator("git_scan_paths", mode="before")
    @classmethod
    def _parse_git_paths(cls, v: object) -> list[str]:
        if isinstance(v, str):
            return [p.strip() for p in v.split(",") if p.strip()]
        return v  # type: ignore[return-value]

    @field_validator("log_level")
    @classmethod
    def _upper_log_level(cls, v: str) -> str:
        return v.upper()


settings = Settings()
