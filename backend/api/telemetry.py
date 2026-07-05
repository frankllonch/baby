from __future__ import annotations

import time
from datetime import datetime, timezone

from fastapi import APIRouter, Query

from core.config import settings
from models.telemetry import TelemetryRange, TelemetryStatus
from services.telemetry import store

router = APIRouter()

# Window definitions: seconds back from now (None = from midnight), query step
_WINDOWS: dict[str, dict] = {
    "1h":    {"seconds": 3_600,      "step": 30},
    "today": {"seconds": None,       "step": 60},
    "7d":    {"seconds": 604_800,    "step": 300},
    "30d":   {"seconds": 2_592_000,  "step": 1_200},
}

_DEFAULT_SERIES = "cpu,mem"


@router.get("/range", response_model=TelemetryRange)
async def range_query(
    window: str = Query("1h", pattern="^(1h|today|7d|30d)$"),
    series: str = Query(_DEFAULT_SERIES),
) -> TelemetryRange:
    """
    Return downsampled historical metric series for the requested time window.

    ``series`` is a comma-separated list drawn from:
    cpu, mem, swap, disk, disk_read, disk_write, net_recv, net_sent, battery.

    The step size is chosen per window to keep point counts under ~2 000
    so chart rendering stays fast regardless of how long the process has run.
    """
    requested = [
        s.strip() for s in series.split(",")
        if s.strip() in store.SERIES_MAP
    ]
    if not requested:
        requested = ["cpu", "mem"]

    now = int(time.time())
    wdef = _WINDOWS[window]
    step = wdef["step"]

    if window == "today":
        midnight = datetime.now(tz=timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        from_ts = int(midnight.timestamp())
    else:
        from_ts = now - wdef["seconds"]

    series_data = await store.query_range(from_ts, now, step, requested)

    return TelemetryRange(
        window=window,
        from_ts=from_ts,
        to_ts=now,
        step_seconds=step,
        series=series_data,
    )


@router.get("/status", response_model=TelemetryStatus)
async def telemetry_status() -> TelemetryStatus:
    """Return storage stats: row count, time range covered, DB size."""
    return await store.get_status(settings.retention_days, settings.telemetry_interval)
