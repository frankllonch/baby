from __future__ import annotations

import logging
import time
from pathlib import Path

from models.common import CapabilityStatus
from models.devenv import PythonSnapshot, ToolInfo
from services.devenv.shell import cmd_exists, run_cmd

logger = logging.getLogger("baby.devenv.python")

_cache: PythonSnapshot | None = None
_cache_expires: float = 0.0
_CACHE_TTL = 300.0


async def get_python_snapshot() -> PythonSnapshot:
    global _cache, _cache_expires
    if _cache is not None and time.monotonic() < _cache_expires:
        return _cache

    snap = await _fetch()
    _cache = snap
    _cache_expires = time.monotonic() + _CACHE_TTL
    return snap


async def _fetch() -> PythonSnapshot:
    import asyncio

    results = await asyncio.gather(
        _probe_python(),
        _probe_pyenv(),
        _probe_uv(),
        _probe_pip(),
        return_exceptions=True,
    )

    def unpack(r: object, default: ToolInfo) -> ToolInfo:
        return r if isinstance(r, ToolInfo) else default

    fallback = ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="probe failed")
    python_tool = unpack(results[0], fallback)
    pyenv_tool  = unpack(results[1], fallback)
    uv_tool     = unpack(results[2], fallback)
    pip_tool    = unpack(results[3], fallback)

    pip_cache_dir = await _pip_cache_dir() if pip_tool.status != CapabilityStatus.UNAVAILABLE else None
    uv_cache_dir  = await _uv_cache_dir()  if uv_tool.status  != CapabilityStatus.UNAVAILABLE else None

    return PythonSnapshot(
        tool=python_tool,
        pyenv=pyenv_tool,
        uv=uv_tool,
        pip=pip_tool,
        pip_cache_dir=pip_cache_dir,
        uv_cache_dir=uv_cache_dir,
    )


async def _probe_python() -> ToolInfo:
    ok, out = await run_cmd(["python3", "--version"], timeout=5.0)
    if ok:
        version = out.replace("Python ", "").strip()
        return ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)
    return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="python3 not found")


async def _probe_pyenv() -> ToolInfo:
    # pyenv is sometimes available as a binary, sometimes only via shell shim.
    # Check binary first, then fall back to checking ~/.pyenv directory.
    if cmd_exists("pyenv"):
        ok, out = await run_cmd(["pyenv", "--version"], timeout=5.0)
        if ok:
            version = out.replace("pyenv ", "").strip()
            return ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)

    pyenv_dir = Path.home() / ".pyenv"
    if pyenv_dir.is_dir():
        return ToolInfo(
            status=CapabilityStatus.DEGRADED,
            reason="~/.pyenv found but pyenv binary not on PATH",
        )

    return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="pyenv not installed")


async def _probe_uv() -> ToolInfo:
    if not cmd_exists("uv"):
        return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="uv not found on PATH")
    ok, out = await run_cmd(["uv", "--version"], timeout=5.0)
    if ok:
        version = out.replace("uv ", "").strip().split()[0]
        return ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)
    return ToolInfo(status=CapabilityStatus.DEGRADED, reason="uv --version failed")


async def _probe_pip() -> ToolInfo:
    if not cmd_exists("pip3") and not cmd_exists("pip"):
        return ToolInfo(status=CapabilityStatus.UNAVAILABLE, reason="pip not found on PATH")
    cmd = "pip3" if cmd_exists("pip3") else "pip"
    ok, out = await run_cmd([cmd, "--version"], timeout=5.0)
    if ok:
        # "pip 24.0 from /path/to/pip (python 3.11)"
        version = out.split()[1] if len(out.split()) > 1 else out
        return ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)
    return ToolInfo(status=CapabilityStatus.DEGRADED, reason="pip --version failed")


async def _pip_cache_dir() -> str | None:
    cmd = "pip3" if cmd_exists("pip3") else "pip"
    ok, out = await run_cmd([cmd, "cache", "dir"], timeout=5.0)
    return out.strip() if ok and out.strip() else None


async def _uv_cache_dir() -> str | None:
    ok, out = await run_cmd(["uv", "cache", "dir"], timeout=5.0)
    return out.strip() if ok and out.strip() else None
