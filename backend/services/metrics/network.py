from __future__ import annotations

import psutil
import time
from models.metrics import NetworkMetrics

_prev: tuple[float, int, int] | None = None


def get_network_metrics() -> NetworkMetrics:
    global _prev
    io = psutil.net_io_counters()
    now = time.monotonic()

    sent_rate = 0.0
    recv_rate = 0.0
    if _prev:
        elapsed = now - _prev[0]
        if elapsed > 0:
            sent_rate = (io.bytes_sent - _prev[1]) / elapsed
            recv_rate = (io.bytes_recv - _prev[2]) / elapsed
    _prev = (now, io.bytes_sent, io.bytes_recv)

    try:
        connections = len(psutil.net_connections())
    except psutil.AccessDenied:
        connections = 0

    return NetworkMetrics(
        bytes_sent_sec=max(0.0, sent_rate),
        bytes_recv_sec=max(0.0, recv_rate),
        connections=connections,
    )
