import subprocess
from models.metrics import GpuMetrics


def get_gpu_metrics() -> GpuMetrics:
    result = _try_ioreg()
    if result:
        return result
    return GpuMetrics(available=False, utilization=None, memory_used=None, memory_total=None)


def _try_ioreg() -> GpuMetrics | None:
    try:
        result = subprocess.run(
            ["ioreg", "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
            capture_output=True, text=True, timeout=3,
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
    except Exception:
        return None


def _parse_value(text: str, key: str) -> float | None:
    for line in text.splitlines():
        if key in line and "=" in line:
            try:
                return float(line.split("=")[-1].strip())
            except ValueError:
                pass
    return None
