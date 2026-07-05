from __future__ import annotations

import psutil
import time
from models.metrics import DiskMetrics

_prev: tuple[float, int, int] | None = None


def get_disk_metrics() -> DiskMetrics:
    global _prev
    usage = psutil.disk_usage("/")
    io = psutil.disk_io_counters()

    now = time.monotonic()
    read_rate = 0.0
    write_rate = 0.0
    if io and _prev:
        elapsed = now - _prev[0]
        if elapsed > 0:
            read_rate = (io.read_bytes - _prev[1]) / elapsed
            write_rate = (io.write_bytes - _prev[2]) / elapsed
    if io:
        _prev = (now, io.read_bytes, io.write_bytes)

    return DiskMetrics(
        total=usage.total,
        used=usage.used,
        free=usage.free,
        percent=usage.percent,
        read_bytes_sec=max(0.0, read_rate),
        write_bytes_sec=max(0.0, write_rate),
    )
