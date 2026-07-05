from __future__ import annotations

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

ACTION_ID = "uv"
_LABEL = "uv Cache Clean"
_CMD = "uv cache clean"


async def probe() -> MaintenanceCapability:
    if not cmd_exists("uv"):
        return MaintenanceCapability(
            action_id=ACTION_ID, label=_LABEL, tool="uv",
            status=MaintenanceCapabilityStatus.UNAVAILABLE,
            reason="uv not found on PATH",
            supports_preview=True, is_destructive=False,
        )
    return MaintenanceCapability(
        action_id=ACTION_ID, label=_LABEL, tool="uv",
        status=MaintenanceCapabilityStatus.AVAILABLE,
        supports_preview=True, is_destructive=False,
    )


async def preview() -> ActionPreview:
    if not cmd_exists("uv"):
        return ActionPreview(
            action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
            details=["uv is not installed on this machine."],
            warning="uv not found on PATH",
        )

    details: list[str] = []
    estimated_bytes: int | None = None

    ok, cache_dir = await run_cmd(["uv", "cache", "dir"], timeout=8.0)
    if ok and cache_dir:
        details.append(f"Cache directory: {cache_dir.strip()}")
        ok2, du_out = await run_cmd(["du", "-sh", cache_dir.strip()], timeout=15.0)
        if ok2 and du_out:
            size_str = du_out.split()[0] if du_out.split() else "?"
            details.append(f"Current cache size: {size_str}")
        ok3, du_k = await run_cmd(["du", "-sk", cache_dir.strip()], timeout=15.0)
        if ok3 and du_k:
            try:
                estimated_bytes = int(du_k.split()[0]) * 1024
            except (ValueError, IndexError):
                pass
    else:
        details.append("Could not determine uv cache directory.")

    return ActionPreview(
        action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
        estimated_space_bytes=estimated_bytes,
        details=details,
    )


async def execute() -> ExecutionResult:
    t0 = time.monotonic()
    if not cmd_exists("uv"):
        return ExecutionResult(
            success=False, action_id=ACTION_ID, operation=_LABEL,
            message="uv not found on PATH", output="",
            metrics=CleanupMetrics(),
            duration_seconds=round(time.monotonic() - t0, 2),
        )

    ok, out = await run_cmd(["uv", "cache", "clean"], timeout=60.0)
    return ExecutionResult(
        success=ok, action_id=ACTION_ID, operation=_LABEL,
        message="uv cache cleaned" if ok else "uv cache clean failed",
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
