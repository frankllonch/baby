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

ACTION_ID = "docker"
_LABEL = "Docker Prune"
_CMD = "docker system prune -f"


async def probe() -> MaintenanceCapability:
    if not cmd_exists("docker"):
        return MaintenanceCapability(
            action_id=ACTION_ID, label=_LABEL, tool="docker",
            status=MaintenanceCapabilityStatus.UNAVAILABLE,
            reason="docker not found on PATH",
            supports_preview=True, is_destructive=True,
        )

    ok, _ = await run_cmd(["docker", "info"], timeout=8.0)
    if not ok:
        return MaintenanceCapability(
            action_id=ACTION_ID, label=_LABEL, tool="docker",
            status=MaintenanceCapabilityStatus.DEGRADED,
            reason="Docker daemon is not running",
            supports_preview=True, is_destructive=True,
        )

    return MaintenanceCapability(
        action_id=ACTION_ID, label=_LABEL, tool="docker",
        status=MaintenanceCapabilityStatus.AVAILABLE,
        supports_preview=True, is_destructive=True,
    )


async def preview() -> ActionPreview:
    if not cmd_exists("docker"):
        return ActionPreview(
            action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
            details=["docker is not installed on this machine."],
            warning="docker not found on PATH",
        )

    details: list[str] = []
    ok, out = await run_cmd(["docker", "system", "df"], timeout=15.0)
    if ok and out:
        for line in out.splitlines():
            if line.strip():
                details.append(line.strip())
    else:
        details.append("Docker daemon may not be running — 'docker info' to verify.")

    return ActionPreview(
        action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
        details=details,
        warning=(
            "Removes stopped containers, unused networks, dangling images, "
            "and build cache. Running containers are NOT affected."
        ),
    )


async def execute() -> ExecutionResult:
    t0 = time.monotonic()
    if not cmd_exists("docker"):
        return ExecutionResult(
            success=False, action_id=ACTION_ID, operation=_LABEL,
            message="docker not found on PATH", output="",
            metrics=CleanupMetrics(),
            duration_seconds=round(time.monotonic() - t0, 2),
        )

    ok, out = await run_cmd(["docker", "system", "prune", "-f"], timeout=300.0)
    return ExecutionResult(
        success=ok, action_id=ACTION_ID, operation=_LABEL,
        message="Docker pruned" if ok else "Docker prune failed",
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
    m = re.search(
        r"Total reclaimed space:\s+(\d+\.?\d*)\s*(GB|MB|KB|B)",
        output, re.IGNORECASE,
    )
    if m:
        val = float(m.group(1))
        mult = {"GB": 1_073_741_824, "MB": 1_048_576, "KB": 1_024, "B": 1}
        return int(val * mult.get(m.group(2).upper(), 1))
    return None
