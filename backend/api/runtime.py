from __future__ import annotations

import logging

from fastapi import APIRouter

from core.config import settings
from models.runtime import RuntimePrefs, RuntimePrefsUpdate, StartupStatus
from services.runtime import preferences as prefs_svc
from services.runtime import startup as startup_svc

router = APIRouter()
logger = logging.getLogger("baby.api.runtime")


@router.get("/prefs", response_model=RuntimePrefs)
async def get_prefs() -> RuntimePrefs:
    """Return the persisted runtime preferences (selected provider/model, etc.)."""
    return prefs_svc.read()


@router.put("/prefs", response_model=RuntimePrefs)
async def update_prefs(body: RuntimePrefsUpdate) -> RuntimePrefs:
    """Partially update and persist runtime preferences."""
    return prefs_svc.write(body)


@router.get("/startup", response_model=StartupStatus)
async def startup_status() -> StartupStatus:
    """
    Run quick health probes and return service availability.

    Checks: Ollama, LM Studio, Docker, data directory, and audit DB.
    Designed to complete in under 5 seconds even when all services are down.
    """
    return await startup_svc.run_startup_checks(
        ollama_url=settings.ollama_base_url,
        lmstudio_url=settings.lmstudio_base_url,
        data_dir=settings.data_dir,
    )
