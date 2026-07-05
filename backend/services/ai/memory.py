from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from models.ai import MemoryData, MemoryWrite

logger = logging.getLogger("baby.ai.memory")

_MEMORY_PATH: Path | None = None
_MAX_RECENT_TASKS = 20


def setup_memory(data_dir: str) -> None:
    global _MEMORY_PATH
    p = Path(os.path.expanduser(data_dir))
    p.mkdir(parents=True, exist_ok=True)
    _MEMORY_PATH = p / "memory.json"
    logger.info("ai memory path=%s", _MEMORY_PATH)


def _path() -> Path:
    if _MEMORY_PATH is None:
        fallback = Path.home() / ".baby" / "memory.json"
        fallback.parent.mkdir(parents=True, exist_ok=True)
        return fallback
    return _MEMORY_PATH


def read() -> MemoryData:
    p = _path()
    if not p.exists():
        return MemoryData()
    try:
        raw = json.loads(p.read_text())
        return MemoryData.model_validate(raw)
    except Exception as exc:
        logger.warning("memory read failed: %s — returning empty", exc)
        return MemoryData()


def write(update: MemoryWrite) -> MemoryData:
    current = read()
    patch = update.model_dump(exclude_none=True)
    updated = current.model_copy(update=patch)
    p = _path()
    try:
        p.write_text(updated.model_dump_json(indent=2))
        logger.info("ai memory updated fields=%s", list(patch.keys()))
    except Exception as exc:
        logger.error("memory write failed: %s", exc)
    return updated


def append_recent_task(task: str) -> None:
    """Add a task string to recent_tasks, keeping the newest N."""
    current = read()
    tasks = [t for t in current.recent_tasks if t != task]
    tasks.insert(0, task)
    tasks = tasks[:_MAX_RECENT_TASKS]
    write(MemoryWrite(recent_tasks=tasks))
