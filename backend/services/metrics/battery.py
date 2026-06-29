import subprocess
import psutil
from models.metrics import BatteryMetrics


def get_battery_metrics() -> BatteryMetrics:
    bat = psutil.sensors_battery()
    if bat is None:
        return BatteryMetrics(
            percent=None, charging=None, time_left=None,
            power_plugged=None, cycle_count=None,
        )
    return BatteryMetrics(
        percent=bat.percent,
        charging=bat.power_plugged and bat.percent < 100,
        time_left=bat.secsleft if bat.secsleft > 0 else None,
        power_plugged=bat.power_plugged,
        cycle_count=_get_cycle_count(),
    )


def _get_cycle_count() -> int | None:
    try:
        result = subprocess.run(
            ["system_profiler", "SPPowerDataType"],
            capture_output=True, text=True, timeout=5,
        )
        for line in result.stdout.splitlines():
            if "Cycle Count" in line:
                parts = line.split(":")
                if len(parts) == 2:
                    return int(parts[1].strip())
    except Exception:
        pass
    return None
