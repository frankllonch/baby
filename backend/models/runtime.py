from __future__ import annotations

from datetime import datetime, timezone
from pydantic import BaseModel, Field


# ── Runtime preferences ───────────────────────────────────────────────────────

class RuntimePrefs(BaseModel):
    """Persisted user preferences — selected AI provider/model and related settings."""

    selected_provider: str = "ollama"
    selected_model: str = ""
    default_provider: str | None = None
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )


class RuntimePrefsUpdate(BaseModel):
    """Partial update — only supplied fields are written."""

    selected_provider: str | None = None
    selected_model: str | None = None
    default_provider: str | None = None


# ── Startup health check ──────────────────────────────────────────────────────

class ServiceCheck(BaseModel):
    name: str
    ok: bool
    message: str
    hint: str | None = None


class StartupStatus(BaseModel):
    ok: bool
    ai_available: bool
    checks: list[ServiceCheck]
    probe_ms: int
