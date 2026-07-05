from __future__ import annotations

import asyncio
import logging
import os
import time
from pathlib import Path

from models.cleanup import HugeFolder, HugeFolderScan
from services.devenv.shell import run_cmd

logger = logging.getLogger("baby.maintenance.huge_folders")

# Hard directories to never descend into during home-level scans.
_PRUNE_NAMES = {
    ".Trash", ".cache", ".npm", ".cargo", "node_modules",
    ".venv", "venv", ".git",
}

_CONCURRENCY = 8  # max parallel du calls


async def scan(
    root: str = "~",
    min_size_gb: float = 0.1,
    max_depth: int = 4,
    top_n: int = 20,
) -> HugeFolderScan:
    root_path = str(Path(os.path.expanduser(root)))
    min_bytes = int(min_size_gb * 1_073_741_824)
    t0 = time.monotonic()

    try:
        entries = [
            e for e in os.scandir(root_path)
            if e.is_dir(follow_symlinks=False) and e.name not in _PRUNE_NAMES
        ]
    except PermissionError:
        entries = []

    sem = asyncio.Semaphore(_CONCURRENCY)

    async def probe_dir(path: str) -> HugeFolder | None:
        async with sem:
            ok, out = await run_cmd(["du", "-sk", path], timeout=30.0)
        if not ok or not out:
            return None
        parts = out.split()
        if not parts:
            return None
        try:
            size_bytes = int(parts[0]) * 1024
        except ValueError:
            return None
        if size_bytes < min_bytes:
            return None
        return HugeFolder(path=path, size_bytes=size_bytes)

    tasks = [probe_dir(e.path) for e in entries]
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results: list[HugeFolder] = []
    total_bytes = 0
    for item in raw:
        if isinstance(item, HugeFolder):
            results.append(item)
            total_bytes += item.size_bytes

    results.sort(key=lambda f: f.size_bytes, reverse=True)

    return HugeFolderScan(
        root_path=root_path,
        results=results[:top_n],
        total_scanned_bytes=total_bytes,
        min_size_bytes=min_bytes,
        scan_duration_seconds=round(time.monotonic() - t0, 2),
    )
