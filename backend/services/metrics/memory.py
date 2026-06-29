import psutil
from models.metrics import MemoryMetrics


def get_memory_metrics() -> MemoryMetrics:
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return MemoryMetrics(
        total=ram.total,
        available=ram.available,
        used=ram.used,
        percent=ram.percent,
        swap_total=swap.total,
        swap_used=swap.used,
        swap_percent=swap.percent,
    )
