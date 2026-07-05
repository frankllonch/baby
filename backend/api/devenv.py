from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter

from core.config import settings
from models.devenv import DevenvSnapshot, DockerSnapshot, GitSnapshot, HomebrewSnapshot, NodeSnapshot, PythonSnapshot
from services.devenv import docker as docker_svc
from services.devenv import git as git_svc
from services.devenv import homebrew as brew_svc
from services.devenv import node_env as node_svc
from services.devenv import python_env as python_svc

logger = logging.getLogger("baby.api.devenv")
router = APIRouter()


@router.get("/snapshot", response_model=DevenvSnapshot)
async def devenv_snapshot() -> DevenvSnapshot:
    """
    Full developer-environment snapshot.

    Gathers Docker, Homebrew, Python, Node, and Git data in parallel.
    Each subsystem has its own server-side TTL cache so repeated calls
    are cheap.  Any unavailable tool returns a degraded/unavailable status
    rather than a 500.
    """
    results = await asyncio.gather(
        docker_svc.get_docker_snapshot(),
        brew_svc.get_homebrew_snapshot(),
        python_svc.get_python_snapshot(),
        node_svc.get_node_snapshot(),
        git_svc.get_git_snapshot(settings.git_scan_paths),
        return_exceptions=True,
    )

    def safe_docker(r: object) -> DockerSnapshot:
        from models.common import CapabilityStatus
        from models.devenv import ToolInfo
        return r if isinstance(r, DockerSnapshot) else DockerSnapshot(
            tool=ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="collection failed")
        )

    def safe_homebrew(r: object) -> HomebrewSnapshot:
        from models.common import CapabilityStatus
        from models.devenv import ToolInfo
        return r if isinstance(r, HomebrewSnapshot) else HomebrewSnapshot(
            tool=ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="collection failed")
        )

    def safe_python(r: object) -> PythonSnapshot:
        from models.common import CapabilityStatus
        from models.devenv import ToolInfo
        t = ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="collection failed")
        return r if isinstance(r, PythonSnapshot) else PythonSnapshot(tool=t, pyenv=t, uv=t, pip=t)

    def safe_node(r: object) -> NodeSnapshot:
        from models.common import CapabilityStatus
        from models.devenv import ToolInfo
        t = ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="collection failed")
        return r if isinstance(r, NodeSnapshot) else NodeSnapshot(tool=t, nvm=t, npm=t)

    def safe_git(r: object) -> GitSnapshot:
        from models.common import CapabilityStatus
        from models.devenv import ToolInfo
        return r if isinstance(r, GitSnapshot) else GitSnapshot(
            tool=ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="collection failed")
        )

    return DevenvSnapshot(
        docker=safe_docker(results[0]),
        homebrew=safe_homebrew(results[1]),
        python=safe_python(results[2]),
        node=safe_node(results[3]),
        git=safe_git(results[4]),
    )


@router.get("/docker", response_model=DockerSnapshot)
async def devenv_docker() -> DockerSnapshot:
    return await docker_svc.get_docker_snapshot()


@router.get("/homebrew", response_model=HomebrewSnapshot)
async def devenv_homebrew() -> HomebrewSnapshot:
    return await brew_svc.get_homebrew_snapshot()


@router.get("/python", response_model=PythonSnapshot)
async def devenv_python() -> PythonSnapshot:
    return await python_svc.get_python_snapshot()


@router.get("/node", response_model=NodeSnapshot)
async def devenv_node() -> NodeSnapshot:
    return await node_svc.get_node_snapshot()


@router.get("/git", response_model=GitSnapshot)
async def devenv_git() -> GitSnapshot:
    return await git_svc.get_git_snapshot(settings.git_scan_paths)
