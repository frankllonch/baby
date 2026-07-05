from __future__ import annotations

import logging
import time
from pathlib import Path

from models.common import CapabilityStatus
from models.devenv import NodeSnapshot, ToolInfo
from services.devenv.shell import cmd_exists, run_cmd

logger = logging.getLogger("baby.devenv.node")

_cache: NodeSnapshot | None = None
_cache_expires: float = 0.0
_CACHE_TTL = 300.0


async def get_node_snapshot() -> NodeSnapshot:
    global _cache, _cache_expires
    if _cache is not None and time.monotonic() < _cache_expires:
        return _cache

    snap = await _fetch()
    _cache = snap
    _cache_expires = time.monotonic() + _CACHE_TTL
    return snap


async def _fetch() -> NodeSnapshot:
    import asyncio

    results = await asyncio.gather(
        _probe_node(),
        _probe_nvm(),
        _probe_npm(),
        return_exceptions=True,
    )

    def unpack(r: object, default: ToolInfo) -> ToolInfo:
        return r if isinstance(r, ToolInfo) else default

    fallback = ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="probe failed")
    node_tool = unpack(results[0], fallback)
    nvm_tool  = unpack(results[1], fallback)
    npm_tool  = unpack(results[2], fallback)

    npm_cache_dir = await _npm_cache_dir() if npm_tool.status != CapabilityStatus.UNAVAILABLE else None

    return NodeSnapshot(
        tool=node_tool,
        nvm=nvm_tool,
        npm=npm_tool,
        npm_cache_dir=npm_cache_dir,
    )


async def _probe_node() -> ToolInfo:
    if not cmd_exists("node"):
        return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="node not found on PATH")
    ok, out = await run_cmd(["node", "--version"], timeout=5.0)
    if ok:
        version = out.strip().lstrip("v")
        return ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)
    return ToolInfo(status=CapabilityStatus.DEGRADED, reason="node --version failed")


async def _probe_nvm() -> ToolInfo:
    # nvm is a shell function, not a binary — shutil.which won't find it.
    # We detect it by inspecting the filesystem instead.
    nvm_dir = Path.home() / ".nvm"
    if not nvm_dir.is_dir():
        return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="nvm not installed (~/.nvm absent)")

    # Discover installed node versions via the nvm versions directory.
    versions_dir = nvm_dir / "versions" / "node"
    if versions_dir.is_dir():
        try:
            versions = sorted(
                [p.name.lstrip("v") for p in versions_dir.iterdir() if p.is_dir()],
                reverse=True,
            )
            version_str = versions[0] if versions else None
            return ToolInfo(
                status=CapabilityStatus.AVAILABLE,
                version=f"{len(versions)} versions" + (f" (latest {version_str})" if version_str else ""),
            )
        except OSError:
            pass

    return ToolInfo(
        status=CapabilityStatus.DEGRADED,
        reason="~/.nvm present but versions directory not readable",
    )


async def _probe_npm() -> ToolInfo:
    if not cmd_exists("npm"):
        return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="npm not found on PATH")
    ok, out = await run_cmd(["npm", "--version"], timeout=5.0)
    if ok:
        return ToolInfo(status=CapabilityStatus.AVAILABLE, version=out.strip())
    return ToolInfo(status=CapabilityStatus.DEGRADED, reason="npm --version failed")


async def _npm_cache_dir() -> str | None:
    ok, out = await run_cmd(["npm", "config", "get", "cache"], timeout=5.0)
    return out.strip() if ok and out.strip() and out.strip() != "undefined" else None
