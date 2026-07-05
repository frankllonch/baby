from __future__ import annotations

import json
import logging
import time

from models.common import CapabilityStatus
from models.devenv import (
    BrewService,
    HomebrewSnapshot,
    OutdatedPackage,
    ToolInfo,
)
from services.devenv.shell import cmd_exists, run_cmd

logger = logging.getLogger("baby.devenv.homebrew")

_cache: HomebrewSnapshot | None = None
_cache_expires: float = 0.0
_CACHE_TTL = 120.0


async def get_homebrew_snapshot() -> HomebrewSnapshot:
    global _cache, _cache_expires
    if _cache is not None and time.monotonic() < _cache_expires:
        return _cache

    snap = await _fetch()
    _cache = snap
    _cache_expires = time.monotonic() + _CACHE_TTL
    return snap


async def _fetch() -> HomebrewSnapshot:
    if not cmd_exists("brew"):
        return HomebrewSnapshot(
            tool=ToolInfo(
                status=CapabilityStatus.UNAVAILABLE,
                reason="brew not found on PATH",
            )
        )

    ok, version_out = await run_cmd(["brew", "--version"], timeout=8.0)
    if not ok:
        return HomebrewSnapshot(
            tool=ToolInfo(
                status=CapabilityStatus.DEGRADED,
                reason="brew --version failed",
            )
        )

    version = version_out.splitlines()[0].replace("Homebrew ", "").strip() if version_out else None
    tool = ToolInfo(status=CapabilityStatus.AVAILABLE, version=version)

    import asyncio

    formulae_ok, formulae_out = await run_cmd(["brew", "list", "--formula", "-1"], timeout=20.0)
    casks_ok, casks_out = await run_cmd(["brew", "list", "--cask", "-1"], timeout=20.0)
    outdated_ok, outdated_out = await run_cmd(["brew", "outdated", "--json=v2"], timeout=30.0)
    services_ok, services_out = await run_cmd(["brew", "services", "list", "--json"], timeout=15.0)

    formulae_count = len([l for l in formulae_out.splitlines() if l.strip()]) if formulae_ok else 0
    casks_count = len([l for l in casks_out.splitlines() if l.strip()]) if casks_ok else 0

    outdated: list[OutdatedPackage] = []
    if outdated_ok:
        try:
            data = json.loads(outdated_out)
            for pkg in data.get("formulae", []) + data.get("casks", []):
                outdated.append(OutdatedPackage(
                    name=pkg.get("name", ""),
                    installed=", ".join(pkg.get("installed_versions", [])),
                    available=pkg.get("current_version", ""),
                ))
        except (json.JSONDecodeError, KeyError):
            pass

    services: list[BrewService] = []
    if services_ok:
        try:
            for svc in json.loads(services_out):
                services.append(BrewService(
                    name=svc.get("name", ""),
                    status=svc.get("status", "none"),
                ))
        except (json.JSONDecodeError, KeyError):
            pass

    return HomebrewSnapshot(
        tool=tool,
        formulae_count=formulae_count,
        casks_count=casks_count,
        outdated=outdated,
        services=services,
    )
