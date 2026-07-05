from __future__ import annotations

from pydantic import BaseModel


class MetricSample(BaseModel):
    ts: int                     # Unix timestamp (seconds)
    cpu_pct: float
    mem_pct: float
    swap_pct: float | None = None
    disk_pct: float
    disk_read_bps: float
    disk_write_bps: float
    net_recv_bps: float
    net_sent_bps: float
    battery_pct: float | None = None


class TimePoint(BaseModel):
    ts: int                     # Unix timestamp (seconds)
    v: float | None = None      # None when bucket has no data


class TelemetryRange(BaseModel):
    window: str                 # "1h" | "today" | "7d" | "30d"
    from_ts: int
    to_ts: int
    step_seconds: int
    series: dict[str, list[TimePoint]]


class TelemetryStatus(BaseModel):
    rows: int
    oldest_ts: int | None
    newest_ts: int | None
    db_size_bytes: int
    retention_days: int
    telemetry_interval: float
