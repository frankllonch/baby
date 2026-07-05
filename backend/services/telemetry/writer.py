from __future__ import annotations

import logging
import time

from models.telemetry import MetricSample
from services.metrics.collector import get_last_payload
from services.telemetry import store

logger = logging.getLogger("baby.telemetry.writer")

_err_count = 0
_LOG_EVERY = 30


async def sample_and_store() -> None:
    """
    Read the most recently collected metrics snapshot and persist it to SQLite.

    Runs on a separate interval from the WebSocket broadcast so we never
    trigger a second psutil call.  If no snapshot is available yet
    (the broadcast job hasn't fired once), the write is skipped silently.
    """
    global _err_count
    try:
        payload = get_last_payload()
        if payload is None:
            return

        cpu_d  = payload.get("cpu", {})
        mem_d  = payload.get("memory", {})
        disk_d = payload.get("disk", {})
        net_d  = payload.get("network", {})
        bat_d  = payload.get("battery", {})

        swap_pct: float | None = (
            float(mem_d["swap_percent"])
            if mem_d.get("swap_total", 0) > 0
            else None
        )

        sample = MetricSample(
            ts=int(time.time()),
            cpu_pct=float(cpu_d.get("total_percent", 0.0)),
            mem_pct=float(mem_d.get("percent", 0.0)),
            swap_pct=swap_pct,
            disk_pct=float(disk_d.get("percent", 0.0)),
            disk_read_bps=float(disk_d.get("read_bytes_sec", 0.0)),
            disk_write_bps=float(disk_d.get("write_bytes_sec", 0.0)),
            net_recv_bps=float(net_d.get("bytes_recv_sec", 0.0)),
            net_sent_bps=float(net_d.get("bytes_sent_sec", 0.0)),
            battery_pct=(
                float(bat_d["percent"]) if bat_d.get("percent") is not None else None
            ),
        )

        await store.write_sample(sample)
        _err_count = 0

    except Exception as exc:
        _err_count += 1
        if _err_count % _LOG_EVERY == 1:
            logger.warning("telemetry write failed (count=%d): %s", _err_count, exc)


async def prune_old(retention_days: int) -> None:
    """Delete samples older than retention_days. Called once at startup and daily."""
    cutoff = int(time.time()) - retention_days * 86_400
    await store.prune(cutoff)
