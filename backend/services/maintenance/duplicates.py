from __future__ import annotations

import hashlib
import logging
import os
import time
from collections import defaultdict
from pathlib import Path

from models.cleanup import DuplicateGroup, DuplicateScan

logger = logging.getLogger("baby.maintenance.duplicates")

_SKIP_DIRS = {"node_modules", ".venv", "venv", ".git", ".Trash"}
_READ_CHUNK = 65536  # 64 KB per read pass


def _md5_file(path: str) -> str | None:
    h = hashlib.md5()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(_READ_CHUNK):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


def _collect_files(
    root: Path,
    min_bytes: int,
    max_files: int,
    current_depth: int = 0,
    max_depth: int = 6,
) -> list[tuple[int, str]]:
    """Return list of (size, path) for regular files above min_bytes."""
    results: list[tuple[int, str]] = []
    if current_depth > max_depth or len(results) >= max_files:
        return results
    try:
        for entry in os.scandir(root):
            if len(results) >= max_files:
                break
            if entry.is_file(follow_symlinks=False):
                try:
                    size = entry.stat(follow_symlinks=False).st_size
                    if size >= min_bytes:
                        results.append((size, entry.path))
                except OSError:
                    pass
            elif entry.is_dir(follow_symlinks=False) and entry.name not in _SKIP_DIRS:
                results.extend(
                    _collect_files(
                        Path(entry.path),
                        min_bytes, max_files - len(results),
                        current_depth + 1, max_depth,
                    )
                )
    except PermissionError:
        pass
    return results


def _find_duplicates_sync(
    root_str: str,
    min_bytes: int,
    max_files: int,
) -> tuple[list[DuplicateGroup], int]:
    root = Path(root_str)
    all_files = _collect_files(root, min_bytes, max_files)

    # Group by size — only files sharing a size need to be hashed.
    by_size: dict[int, list[str]] = defaultdict(list)
    for size, path in all_files:
        by_size[size].append(path)

    candidates = {size: paths for size, paths in by_size.items() if len(paths) >= 2}

    by_hash: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for size, paths in candidates.items():
        for path in paths:
            digest = _md5_file(path)
            if digest is not None:
                by_hash[digest].append((size, path))

    groups: list[DuplicateGroup] = []
    for files_with_size in by_hash.values():
        if len(files_with_size) < 2:
            continue
        size = files_with_size[0][0]
        paths = [p for _, p in files_with_size]
        wasted = size * (len(paths) - 1)
        groups.append(DuplicateGroup(size_bytes=size, files=paths, total_wasted_bytes=wasted))

    groups.sort(key=lambda g: g.total_wasted_bytes, reverse=True)
    return groups, len(all_files)


async def scan(
    root: str = "~/Downloads",
    min_size_mb: float = 1.0,
    max_files: int = 5000,
) -> DuplicateScan:
    import asyncio

    root_path = str(Path(os.path.expanduser(root)))
    min_bytes = int(min_size_mb * 1_048_576)
    t0 = time.monotonic()

    loop = asyncio.get_running_loop()
    groups, files_scanned = await loop.run_in_executor(
        None,
        _find_duplicates_sync,
        root_path, min_bytes, max_files,
    )

    total_wasted = sum(g.total_wasted_bytes for g in groups)

    return DuplicateScan(
        root_path=root_path,
        groups=groups[:50],
        total_wasted_bytes=total_wasted,
        files_scanned=files_scanned,
        scan_duration_seconds=round(time.monotonic() - t0, 2),
    )
