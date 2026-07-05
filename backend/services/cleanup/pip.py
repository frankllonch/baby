from __future__ import annotations

import re
import time

from models.cleanup import (
    ActionPreview,
    CleanupMetrics,
    CleanupResult,
    ExecutionResult,
    MaintenanceCapability,
    MaintenanceCapabilityStatus,
)
from services.devenv.shell import cmd_exists, run_cmd

ACTION_ID = "pip"
_LABEL = "pip Cache Purge"
_CMD = "pip cache purge"


async def probe() -> MaintenanceCapability:
    if not cmd_exists("pip"):
        return MaintenanceCapability(
            action_id=ACTION_ID, label=_LABEL, tool="pip",
            status=MaintenanceCapabilityStatus.UNAVAILABLE,
            reason="pip not found on PATH",
            supports_preview=True, is_destructive=False,
        )
    return MaintenanceCapability(
        action_id=ACTION_ID, label=_LABEL, tool="pip",
        status=MaintenanceCapabilityStatus.AVAILABLE,
        supports_preview=True, is_destructive=False,
    )


async def preview() -> ActionPreview:
    if not cmd_exists("pip"):
        return ActionPreview(
            action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
            details=["pip is not installed on this machine."],
            warning="pip not found on PATH",
        )

    details: list[str] = []
    estimated_bytes: int | None = None

    ok, info_out = await run_cmd(["pip", "cache", "info"], timeout=15.0)
    if ok and info_out:
        for line in info_out.splitlines():
            if line.strip():
                details.append(line.strip())
        estimated_bytes = _parse_cache_size(info_out)
    else:
        details.append("Could not retrieve pip cache info.")

    return ActionPreview(
        action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
        estimated_space_bytes=estimated_bytes,
        details=details,
    )


async def execute() -> ExecutionResult:
    t0 = time.monotonic()
    if not cmd_exists("pip"):
        return ExecutionResult(
            success=False, action_id=ACTION_ID, operation=_LABEL,
            message="pip not found on PATH", output="",
            metrics=CleanupMetrics(),
            duration_seconds=round(time.monotonic() - t0, 2),
        )

    ok, out = await run_cmd(["pip", "cache", "purge"], timeout=60.0)
    return ExecutionResult(
        success=ok, action_id=ACTION_ID, operation=_LABEL,
        message="pip cache purged" if ok else "pip cache purge failed",
        output=out,
        metrics=CleanupMetrics(),
        duration_seconds=round(time.monotonic() - t0, 2),
    )


async def run() -> CleanupResult:
    r = await execute()
    return CleanupResult(
        success=r.success, operation=r.operation,
        reclaimed_bytes=None, message=r.message, output=r.output,
    )


def _parse_cache_size(output: str) -> int | None:
    m = re.search(r"Cache size:\s+(\d+\.?\d*)\s*(GB|MB|KB|B)", output, re.IGNORECASE)
    if m:
        val = float(m.group(1))
        mult = {"GB": 1_073_741_824, "MB": 1_048_576, "KB": 1_024, "B": 1}
        return int(val * mult.get(m.group(2).upper(), 1))
    return None
