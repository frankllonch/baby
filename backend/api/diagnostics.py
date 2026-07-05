from __future__ import annotations

import platform
import sys
import time
from typing import Any

from fastapi import APIRouter

from core.config import settings
from core.registry import registry
from models.common import CapabilityInfo, CapabilityStatus, ProviderStatus
from providers import provider_registry

router = APIRouter()

_start_time = time.time()


@router.get("/info")
async def system_info() -> dict[str, Any]:
    """
    Machine-readable diagnostics snapshot.

    Returns application version, runtime environment, registered services,
    telemetry capabilities, and AI provider reachability.  Designed to be
    polled by health-check scripts and the future baby UI diagnostics panel.
    """
    provider_statuses: list[ProviderStatus] = await provider_registry.probe_all()

    return {
        "app": "baby",
        "version": settings.version,
        "env": settings.env,
        "uptime_seconds": round(time.time() - _start_time, 1),
        "python": sys.version.split()[0],
        "platform": platform.mac_ver()[0] or platform.platform(),
        "services": registry.as_dict(),
        "capabilities": _capability_list(),
        "providers": [p.model_dump() for p in provider_statuses],
        "config": {
            "refresh_interval": settings.refresh_interval,
            "log_level": settings.log_level,
            "ai_provider": settings.ai_provider,
        },
    }


@router.get("/capabilities")
async def capabilities() -> list[CapabilityInfo]:
    """List known telemetry capabilities and their availability on this machine."""
    return _capability_list()


def _capability_list() -> list[CapabilityInfo]:
    """
    Probe which telemetry sources are available without pulling live data.
    These checks are intentionally cheap — no subprocess calls.
    """
    import psutil

    caps: list[CapabilityInfo] = []

    # CPU — always available via psutil
    caps.append(CapabilityInfo(name="cpu", status=CapabilityStatus.AVAILABLE))

    # CPU temperature — macOS doesn't expose this via psutil
    try:
        temps = psutil.sensors_temperatures()
        if temps:
            caps.append(CapabilityInfo(name="cpu_temperature", status=CapabilityStatus.AVAILABLE))
        else:
            caps.append(CapabilityInfo(
                name="cpu_temperature",
                status=CapabilityStatus.UNAVAILABLE,
                reason="No temperature sensors exposed by the OS (common on Apple Silicon via psutil)",
            ))
    except AttributeError:
        caps.append(CapabilityInfo(
            name="cpu_temperature",
            status=CapabilityStatus.UNAVAILABLE,
            reason="psutil.sensors_temperatures() not supported on this platform",
        ))

    # Memory — always available
    caps.append(CapabilityInfo(name="memory", status=CapabilityStatus.AVAILABLE))

    # Disk I/O
    try:
        psutil.disk_io_counters()
        caps.append(CapabilityInfo(name="disk_io", status=CapabilityStatus.AVAILABLE))
    except Exception as exc:
        caps.append(CapabilityInfo(
            name="disk_io",
            status=CapabilityStatus.UNAVAILABLE,
            reason=str(exc),
        ))

    # Network
    caps.append(CapabilityInfo(name="network", status=CapabilityStatus.AVAILABLE))

    # Battery
    bat = psutil.sensors_battery()
    if bat is not None:
        caps.append(CapabilityInfo(name="battery", status=CapabilityStatus.AVAILABLE))
    else:
        caps.append(CapabilityInfo(
            name="battery",
            status=CapabilityStatus.UNAVAILABLE,
            reason="No battery detected (desktop or VM)",
        ))

    # GPU — probed via ioreg; Apple Silicon only
    caps.append(CapabilityInfo(
        name="gpu",
        status=CapabilityStatus.DEGRADED,
        reason="GPU metrics via ioreg are best-effort; availability confirmed at runtime",
    ))

    return caps
