from __future__ import annotations

import os
import time
from pathlib import Path

from models.cleanup import (
    ActionPreview,
    CleanupMetrics,
    CleanupResult,
    ExecutionResult,
    MaintenanceCapability,
    MaintenanceCapabilityStatus,
)
from services.devenv.shell import run_cmd

ACTION_ID = "trash"
_LABEL = "Empty Trash"
_CMD = 'osascript -e \'tell application "Finder" to empty trash\''
_TRASH = Path(os.path.expanduser("~/.Trash"))


def _trash_stats() -> tuple[int, int]:
    """Return (total_bytes, item_count) of ~/.Trash."""
    total, count = 0, 0
    try:
        for entry in _TRASH.iterdir():
            count += 1
            try:
                if entry.is_file(follow_symlinks=False):
                    total += entry.stat(follow_symlinks=False).st_size
                elif entry.is_dir(follow_symlinks=False):
                    for child in entry.rglob("*"):
                        try:
                            if child.is_file(follow_symlinks=False):
                                total += child.stat(follow_symlinks=False).st_size
                        except OSError:
                            pass
            except OSError:
                pass
    except (PermissionError, FileNotFoundError):
        pass
    return total, count


async def probe() -> MaintenanceCapability:
    return MaintenanceCapability(
        action_id=ACTION_ID, label=_LABEL, tool="osascript",
        status=MaintenanceCapabilityStatus.AVAILABLE,
        supports_preview=True, is_destructive=True,
    )


async def preview() -> ActionPreview:
    size_bytes, item_count = _trash_stats()
    details: list[str] = [
        f"Items in Trash: {item_count}",
        f"Estimated size: {_fmt_bytes(size_bytes)}",
        f"Trash location: {_TRASH}",
    ]
    return ActionPreview(
        action_id=ACTION_ID, label=_LABEL, command_display=_CMD,
        estimated_space_bytes=size_bytes,
        details=details,
        warning="This permanently deletes all items in the macOS Trash. This cannot be undone.",
    )


async def execute() -> ExecutionResult:
    t0 = time.monotonic()
    size_before, _ = _trash_stats()

    ok, out = await run_cmd(
        ["osascript", "-e", 'tell application "Finder" to empty trash'],
        timeout=60.0,
    )

    size_after, _ = _trash_stats()
    recovered = max(0, size_before - size_after) if ok else None

    return ExecutionResult(
        success=ok, action_id=ACTION_ID, operation=_LABEL,
        message="Trash emptied" if ok else "Failed to empty trash",
        output=out,
        metrics=CleanupMetrics(
            before_bytes=size_before,
            after_bytes=size_after,
            recovered_bytes=recovered,
        ),
        duration_seconds=round(time.monotonic() - t0, 2),
    )


async def run() -> CleanupResult:
    r = await execute()
    return CleanupResult(
        success=r.success, operation=r.operation,
        reclaimed_bytes=r.metrics.recovered_bytes,
        message=r.message, output=r.output,
    )


def _fmt_bytes(b: int) -> str:
    if b >= 1_073_741_824:
        return f"{b / 1_073_741_824:.1f} GB"
    if b >= 1_048_576:
        return f"{b / 1_048_576:.1f} MB"
    if b >= 1_024:
        return f"{b / 1_024:.0f} KB"
    return f"{b} B"
