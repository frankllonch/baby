from fastapi import APIRouter
from api import metrics, cleanup, homebrew, docker, health

router = APIRouter()
router.include_router(metrics.router, prefix="/api/metrics", tags=["metrics"])
router.include_router(cleanup.router, prefix="/api/cleanup", tags=["cleanup"])
router.include_router(homebrew.router, prefix="/api/homebrew", tags=["homebrew"])
router.include_router(docker.router, prefix="/api/docker", tags=["docker"])
router.include_router(health.router, prefix="/api/health", tags=["health"])
