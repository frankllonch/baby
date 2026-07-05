from __future__ import annotations

import asyncio
import logging

from core.websocket import manager
from services.metrics import cpu, memory, disk, network, battery, gpu, processes

logger = logging.getLogger("baby.metrics.collector")

# Rate-limit repeated error logs so we don't flood stdout at 1 Hz.
_err_count = 0
_LOG_EVERY = 30  # log 1 in 30 consecutive errors (~every 30s)

# Last successfully collected payload — read by the telemetry writer
# without triggering a second psutil call.
_last_payload: dict | None = None


def get_last_payload() -> dict | None:
    return _last_payload


def _collect_sync() -> dict:
    """
    Synchronous collection of all metrics — runs in a thread pool worker.

    Running in a thread keeps the asyncio event loop free during the
    ~70ms that process_iter takes on macOS.  All collectors are safe to
    call from a background thread; module-level state in disk.py and
    network.py is only ever mutated by this one function (APScheduler
    enforces max_instances=1, coalesce=True).
    """
    proc_snap = processes.get_process_snapshot()
    return {
        "cpu": cpu.get_cpu_metrics().model_dump(),
        "memory": memory.get_memory_metrics().model_dump(),
        "disk": disk.get_disk_metrics().model_dump(),
        "network": network.get_network_metrics().model_dump(),
        "battery": battery.get_battery_metrics().model_dump(),
        "gpu": gpu.get_gpu_metrics().model_dump(),
        "processes": [p.model_dump() for p in proc_snap.by_cpu],
        "processes_by_mem": [p.model_dump() for p in proc_snap.by_mem],
    }


async def collect_snapshot() -> dict:
    global _err_count
    try:
        payload = await asyncio.to_thread(_collect_sync)
        _err_count = 0
        return payload
    except Exception as exc:
        _err_count += 1
        if _err_count % _LOG_EVERY == 1:
            logger.warning("collection failed (total=%d): %s", _err_count, exc)
        return {}


async def collect_and_broadcast() -> None:
    global _last_payload
    payload = await collect_snapshot()
    if payload:
        _last_payload = payload
        await manager.broadcast(payload)
