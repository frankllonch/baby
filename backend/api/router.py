from fastapi import APIRouter
from api import metrics, cleanup, homebrew, docker, health, diagnostics, devenv, maintenance, telemetry, ai, runtime

router = APIRouter()
router.include_router(metrics.router,     prefix="/api/metrics",     tags=["metrics"])
router.include_router(cleanup.router,     prefix="/api/cleanup",     tags=["cleanup"])
router.include_router(homebrew.router,    prefix="/api/homebrew",    tags=["homebrew"])
router.include_router(docker.router,      prefix="/api/docker",      tags=["docker"])
router.include_router(health.router,      prefix="/api/health",      tags=["health"])
router.include_router(diagnostics.router, prefix="/api/diagnostics", tags=["diagnostics"])
router.include_router(devenv.router,      prefix="/api/devenv",      tags=["devenv"])
router.include_router(maintenance.router, prefix="/api/maintenance", tags=["maintenance"])
router.include_router(telemetry.router,   prefix="/api/telemetry",   tags=["telemetry"])
router.include_router(ai.router,          prefix="/api/ai",          tags=["ai"])
router.include_router(runtime.router,     prefix="/api/runtime",     tags=["runtime"])
