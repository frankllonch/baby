from __future__ import annotations

import logging
import subprocess
import time

from models.metrics import GpuMetrics

logger = logging.getLogger("baby.metrics.gpu")

# ioreg takes ~20ms. Cache result for 5 seconds — GPU util changes fast enough
# that 5s is still useful, while keeping subprocess overhead low.
# Initialize to -inf so the first access always runs a real probe.
_CACHE: tuple[float, GpuMetrics | None] = (-float("inf"), None)
_CACHE_TTL = 5.0


def get_gpu_metrics() -> GpuMetrics:
    global _CACHE
    now = time.monotonic()
    if now - _CACHE[0] < _CACHE_TTL and _CACHE[1] is not None:
        return _CACHE[1]
    result = _try_ioreg()
    metrics = result if result else GpuMetrics(
        available=False, utilization=None, memory_used=None, memory_total=None,
    )
    _CACHE = (now, metrics)
    return metrics


def _try_ioreg() -> GpuMetrics | None:
    try:
        result = subprocess.run(
            ["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0 or not result.stdout:
            return None
        util = _parse_value(result.stdout, "GPU Core Utilization")
        mem_used = _parse_value(result.stdout, "VRAM,currentUsed")
        mem_total = _parse_value(result.stdout, "VRAM,currentAvailable")
        if util is None:
            return None
        return GpuMetrics(
            available=True,
            utilization=util / 100.0 if util > 1 else util,
            memory_used=int(mem_used) if mem_used is not None else None,
            memory_total=int(mem_total) if mem_total is not None else None,
        )
    except Exception as exc:
        logger.debug("ioreg unavailable: %s", exc)
        return None


def _parse_value(text: str, key: str) -> float | None:
    for line in text.splitlines():
        if key in line and "=" in line:
            try:
                return float(line.split("=")[-1].strip())
            except ValueError:
                pass
    return None
