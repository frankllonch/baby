from __future__ import annotations

import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.router import router
from core.config import settings
from core.logging import setup_logging
from core.registry import registry
from core.scheduler import start_scheduler, stop_scheduler
from core.websocket import manager
from providers import provider_registry
from services.ai import audit as ai_audit
from services.ai import memory as ai_memory
from services.maintenance import audit as maintenance_audit
from services.runtime import audit_store
from services.runtime import preferences as prefs_svc
from services.telemetry import store as telemetry_store
from services.telemetry.writer import prune_old

# Logging is the first thing to initialise — nothing above this line should log.
setup_logging(env=settings.env, log_level=settings.log_level)
logger = logging.getLogger("baby.main")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info(
        "baby starting  version=%s env=%s log_level=%s",
        settings.version,
        settings.env,
        settings.log_level,
    )

    # Initialise telemetry store (synchronous schema setup before requests start).
    db_path = Path(os.path.expanduser(settings.data_dir)) / "telemetry.db"
    telemetry_store.setup_store(str(db_path))

    # Initialise persistent audit store (AI + maintenance history).
    audit_store.setup_audit_store(settings.data_dir)

    # Seed in-memory audit deques from the persistent store so previous-run
    # history is available immediately after restart.
    ai_audit.seed_from_store()
    maintenance_audit.seed_from_store()

    # Initialise local AI memory store.
    ai_memory.setup_memory(settings.data_dir)

    # Initialise runtime preferences.
    prefs_svc.setup_preferences(settings.data_dir)

    # Prune old samples from a previous run.
    await prune_old(settings.retention_days)

    # Register core services for diagnostics enumeration.
    registry.register("websocket_manager", manager)

    # Providers are registered at import time in providers/__init__.py;
    # log their names here for the startup audit trail.
    logger.info("providers available: %s", [p.name for p in provider_registry.all()])

    start_scheduler()
    logger.info(
        "scheduler started  interval=%.1fs  telemetry_interval=%.1fs",
        settings.refresh_interval,
        settings.telemetry_interval,
    )

    yield

    stop_scheduler()
    logger.info("baby shutdown complete")


app = FastAPI(
    title="Baby",
    version=settings.version,
    description="Local-first machine operations console.",
    lifespan=lifespan,
    docs_url="/api/docs" if settings.debug else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)
