from fastapi import APIRouter
from models.cleanup import CleanupResult
from services.cleanup import homebrew, docker, pip, npm, trash, uv

router = APIRouter()


@router.post("/homebrew", response_model=CleanupResult)
async def clean_homebrew() -> CleanupResult:
    return await homebrew.run()


@router.post("/docker", response_model=CleanupResult)
async def clean_docker() -> CleanupResult:
    return await docker.run()


@router.post("/pip", response_model=CleanupResult)
async def clean_pip() -> CleanupResult:
    return await pip.run()


@router.post("/uv", response_model=CleanupResult)
async def clean_uv() -> CleanupResult:
    return await uv.run()


@router.post("/npm", response_model=CleanupResult)
async def clean_npm() -> CleanupResult:
    return await npm.run()


@router.post("/trash", response_model=CleanupResult)
async def empty_trash() -> CleanupResult:
    return await trash.run()
