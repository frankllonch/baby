import asyncio
import os
from pathlib import Path
from models.cleanup import CleanupResult


def _trash_size() -> int:
    trash = Path(os.path.expanduser("~/.Trash"))
    total = 0
    try:
        for item in trash.rglob("*"):
            try:
                total += item.stat().st_size
            except OSError:
                pass
    except Exception:
        pass
    return total


async def run() -> CleanupResult:
    size_before = _trash_size()
    proc = await asyncio.create_subprocess_exec(
        "osascript", "-e", 'tell application "Finder" to empty trash',
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await proc.communicate()
    output = (stdout.decode() + stderr.decode()).strip()
    size_after = _trash_size()
    reclaimed = max(0, size_before - size_after) or size_before
    return CleanupResult(
        success=proc.returncode == 0,
        operation="Empty Trash",
        reclaimed_bytes=reclaimed,
        message="Trash emptied" if proc.returncode == 0 else "Failed to empty trash",
        output=output,
    )
