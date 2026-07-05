from __future__ import annotations

import psutil
from models.metrics import CpuMetrics


def get_cpu_metrics() -> CpuMetrics:
    freq = psutil.cpu_freq()
    return CpuMetrics(
        total_percent=psutil.cpu_percent(interval=None),
        per_core=psutil.cpu_percent(interval=None, percpu=True),
        load_avg=list(psutil.getloadavg()),
        freq_current=freq.current if freq else None,
        freq_max=freq.max if freq else None,
        temperature=_get_temperature(),
    )


def _get_temperature() -> float | None:
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return None
        for key in ("coretemp", "cpu_thermal", "cpu-thermal"):
            if key in temps and temps[key]:
                return temps[key][0].current
        all_entries = [t for entries in temps.values() for t in entries]
        return all_entries[0].current if all_entries else None
    except (AttributeError, NotImplementedError):
        return None
