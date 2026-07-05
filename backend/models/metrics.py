from __future__ import annotations

from pydantic import BaseModel


class CpuMetrics(BaseModel):
    total_percent: float
    per_core: list[float]
    load_avg: list[float]
    freq_current: float | None
    freq_max: float | None
    temperature: float | None


class MemoryMetrics(BaseModel):
    total: int
    available: int
    used: int
    percent: float
    swap_total: int
    swap_used: int
    swap_percent: float


class DiskMetrics(BaseModel):
    total: int
    used: int
    free: int
    percent: float
    read_bytes_sec: float
    write_bytes_sec: float


class NetworkMetrics(BaseModel):
    bytes_sent_sec: float
    bytes_recv_sec: float
    connections: int


class BatteryMetrics(BaseModel):
    percent: float | None
    charging: bool | None
    time_left: float | None
    power_plugged: bool | None
    cycle_count: int | None
    power_source: str | None = None  # "battery" | "ac" | None


class GpuMetrics(BaseModel):
    available: bool
    utilization: float | None
    memory_used: int | None
    memory_total: int | None
