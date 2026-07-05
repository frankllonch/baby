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

ACTION_ID = "homebrew"
_LABEL = "Homebrew Cleanup"
_CMD = "brew cleanup -s"


async def probe() -> MaintenanceCapability:
    if not cmd_exists("brew"):
        return MaintenanceCapability(
            action_id=ACTION_ID, label=_LABEL, tool="brew",
            status=MaintenanceCapabilityStatus.UNAVAILABLE,
            reason="brew not found on PATH",
            supports_preview=True, is_destructive=False,
        )
    return MaintenanceCapability(
        action_id=ACTION_ID, label=_LABEL, tool="brew",
        status=MaintenanceCapabilityStatus.AVAILABLE,
        supports_preview=True, is_destructive=False,
    )


async def preview() -> ActionPreview:
    if not cmd_exists("brew"):
        return ActionPreview(
            action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
            details=["brew is not installed on this machine."],
            warning="brew not found on PATH",
        )

    details: list[str] = []
    estimated_bytes: int | None = None

    ok, out = await run_cmd(["brew", "cleanup", "--dry-run", "-s"], timeout=60.0)
    if out:
        for line in out.splitlines():
            stripped = line.strip()
            if stripped:
                details.append(stripped)

    if not details:
        details.append("No stale files found — cache is already clean.")

    ok2, cache_dir = await run_cmd(["brew", "--cache"], timeout=8.0)
    if ok2 and cache_dir:
        ok3, du_out = await run_cmd(["du", "-sk", cache_dir.strip()], timeout=15.0)
        if ok3 and du_out:
            parts = du_out.split()
            try:
                estimated_bytes = int(parts[0]) * 1024
            except (ValueError, IndexError):
                pass

    return ActionPreview(
        action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
        estimated_space_bytes=estimated_bytes,
        details=details[:50],
    )


async def execute() -> ExecutionResult:
    t0 = time.monotonic()
    if not cmd_exists("brew"):
        return ExecutionResult(
            success=False, action_id=ACTION_ID, operation=_LABEL,
            message="brew not found on PATH", output="",
            metrics=CleanupMetrics(),
            duration_seconds=round(time.monotonic() - t0, 2),
        )

    ok, out = await run_cmd(["brew", "cleanup", "-s"], timeout=120.0)
    return ExecutionResult(
        success=ok, action_id=ACTION_ID, operation=_LABEL,
        message="Homebrew cache cleaned" if ok else "Homebrew cleanup failed",
        output=out,
        metrics=CleanupMetrics(recovered_bytes=_parse_reclaimed(out)),
        duration_seconds=round(time.monotonic() - t0, 2),
    )


async def run() -> CleanupResult:
    r = await execute()
    return CleanupResult(
        success=r.success, operation=r.operation,
        reclaimed_bytes=r.metrics.recovered_bytes,
        message=r.message, output=r.output,
    )


def _parse_reclaimed(output: str) -> int | None:
    for line in output.splitlines():
        if "freed" in line.lower() or "reclaim" in line.lower():
            m = re.search(r"(\d+\.?\d*)\s*(GB|MB|KB)", line, re.IGNORECASE)
            if m:
                val = float(m.group(1))
                mult = {"GB": 1_073_741_824, "MB": 1_048_576, "KB": 1_024}
                return int(val * mult.get(m.group(2).upper(), 1))
    return None
