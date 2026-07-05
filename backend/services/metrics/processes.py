from __future__ import annotations

import logging
import time

import psutil

from models.processes import ProcessInfo, ProcessSnapshot

logger = logging.getLogger("baby.metrics.processes")

ICON_MAP: dict[str, str] = {
    "docker": "◈",
    "python": "◉",
    "python3": "◉",
    "node": "◎",
    "chrome": "◌",
    "cursor": "◆",
    "code": "◆",
    "claude": "◈",
    "git": "◫",
    "postgres": "◉",
    "mongod": "◉",
    "redis": "◎",
    "npm": "◫",
    "yarn": "◫",
    "pnpm": "◫",
    "nginx": "◌",
    "uvicorn": "◉",
    "gunicorn": "◉",
}

_ATTRS = ["pid", "name", "cpu_percent", "memory_info", "memory_percent",
          "status", "username", "create_time"]


def get_process_snapshot(limit: int = 15) -> ProcessSnapshot:
    """
    Scan all processes once and return two ranked lists.

    This function is intentionally synchronous and blocking (~60-80ms on macOS
    with ~300 processes).  Call it from asyncio.to_thread in the collector.
    """
    procs: list[ProcessInfo] = []
    total_mem = psutil.virtual_memory().total

    for proc in psutil.process_iter(_ATTRS):
        try:
            info = proc.info
            mem_info = info.get("memory_info")
            mem_mb = mem_info.rss / (1024 * 1024) if mem_info else 0.0
            mem_pct = info.get("memory_percent") or 0.0
            create_time = info.get("create_time")
            runtime = time.time() - create_time if create_time else None
            name = info.get("name") or ""
            name_lower = name.lower()
            icon = next((v for k, v in ICON_MAP.items() if k in name_lower), None)

            procs.append(ProcessInfo(
                pid=info["pid"],
                name=name,
                cpu_percent=info.get("cpu_percent") or 0.0,
                memory_mb=round(mem_mb, 1),
                memory_percent=round(mem_pct, 2),
                status=info.get("status") or "",
                username=info.get("username") or "",
                runtime_seconds=runtime,
                icon=icon,
            ))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        except Exception as exc:
            logger.debug("process info error: %s", exc)
            continue

    by_cpu = sorted(procs, key=lambda p: p.cpu_percent, reverse=True)[:limit]
    by_mem = sorted(procs, key=lambda p: p.memory_mb, reverse=True)[:limit]
    return ProcessSnapshot(by_cpu=by_cpu, by_mem=by_mem)


def get_top_processes(limit: int = 20) -> list[ProcessInfo]:
    """Legacy function — returns CPU-ranked list. Use get_process_snapshot() for new code."""
    return get_process_snapshot(limit=limit).by_cpu
