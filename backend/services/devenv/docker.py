from __future__ import annotations

import json
import logging
import time

from models.common import CapabilityStatus
from models.devenv import (
    ContainerInfo,
    DockerSnapshot,
    ImageInfo,
    NetworkInfo,
    ToolInfo,
    VolumeInfo,
)
from services.devenv.shell import cmd_exists, run_cmd

logger = logging.getLogger("baby.devenv.docker")

_cache: DockerSnapshot | None = None
_cache_expires: float = 0.0
_CACHE_TTL = 30.0


async def get_docker_snapshot() -> DockerSnapshot:
    global _cache, _cache_expires
    if _cache is not None and time.monotonic() < _cache_expires:
        return _cache

    snap = await _fetch()
    _cache = snap
    _cache_expires = time.monotonic() + _CACHE_TTL
    return snap


async def _fetch() -> DockerSnapshot:
    if not cmd_exists("docker"):
        return DockerSnapshot(
            tool=ToolInfo(
                status=CapabilityStatus.UNAVAILABLE,
                reason="docker not found on PATH",
            )
        )

    # Probe daemon reachability with a cheap command.
    ok, version_out = await run_cmd(["docker", "version", "--format", "{{.Server.Version}}"], timeout=5.0)
    if not ok:
        return DockerSnapshot(
            tool=ToolInfo(
                status=CapabilityStatus.DEGRADED,
                reason="docker daemon not reachable — is Docker Desktop running?",
            )
        )

    tool = ToolInfo(status=CapabilityStatus.AVAILABLE, version=version_out.strip() or None)

    containers, images, volumes, networks = await _gather_resources()
    running = sum(1 for c in containers if c.state == "running")

    return DockerSnapshot(
        tool=tool,
        containers=containers,
        images=images,
        volumes=volumes,
        networks=networks,
        containers_running=running,
    )


async def _gather_resources() -> tuple[
    list[ContainerInfo], list[ImageInfo], list[VolumeInfo], list[NetworkInfo]
]:
    import asyncio

    results = await asyncio.gather(
        _containers(),
        _images(),
        _volumes(),
        _networks(),
        return_exceptions=True,
    )

    def safe(r: object, default: list) -> list:  # type: ignore[type-arg]
        return r if isinstance(r, list) else default

    return (
        safe(results[0], []),
        safe(results[1], []),
        safe(results[2], []),
        safe(results[3], []),
    )


async def _containers() -> list[ContainerInfo]:
    ok, out = await run_cmd(["docker", "ps", "-a", "--format", "json"], timeout=8.0)
    if not ok:
        return []
    items = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            items.append(ContainerInfo(
                id=d.get("ID", "")[:12],
                name=d.get("Names", ""),
                image=d.get("Image", ""),
                status=d.get("Status", ""),
                state=d.get("State", ""),
            ))
        except (json.JSONDecodeError, KeyError):
            continue
    return items


async def _images() -> list[ImageInfo]:
    ok, out = await run_cmd(["docker", "images", "--format", "json"], timeout=8.0)
    if not ok:
        return []
    items = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            items.append(ImageInfo(
                id=d.get("ID", "")[:12],
                repository=d.get("Repository", ""),
                tag=d.get("Tag", ""),
                size=d.get("Size", ""),
            ))
        except (json.JSONDecodeError, KeyError):
            continue
    return items


async def _volumes() -> list[VolumeInfo]:
    ok, out = await run_cmd(["docker", "volume", "ls", "--format", "json"], timeout=8.0)
    if not ok:
        return []
    items = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            items.append(VolumeInfo(
                name=d.get("Name", ""),
                driver=d.get("Driver", ""),
            ))
        except (json.JSONDecodeError, KeyError):
            continue
    return items


async def _networks() -> list[NetworkInfo]:
    ok, out = await run_cmd(["docker", "network", "ls", "--format", "json"], timeout=8.0)
    if not ok:
        return []
    items = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            d = json.loads(line)
            items.append(NetworkInfo(
                id=d.get("ID", "")[:12],
                name=d.get("Name", ""),
                driver=d.get("Driver", ""),
            ))
        except (json.JSONDecodeError, KeyError):
            continue
    return items
