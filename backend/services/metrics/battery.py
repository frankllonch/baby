from __future__ import annotations

import logging
import subprocess
import time

import psutil

from models.metrics import BatteryMetrics

logger = logging.getLogger("baby.metrics.battery")

# system_profiler SPPowerDataType is slow (~130ms) — cache for 5 minutes.
# Initialize to -inf so the first access always fetches a real value.
_CYCLE_CACHE: tuple[float, int | None] = (-float("inf"), None)
_CYCLE_TTL = 300.0

# pmset -g ps is cheap (~12ms) but we still cache it — power source only changes
# when the user plugs/unplugs, so 10 s is fine.
_SOURCE_CACHE: tuple[float, str | None] = (-float("inf"), None)
_SOURCE_TTL = 10.0


def get_battery_metrics() -> BatteryMetrics:
    bat = psutil.sensors_battery()
    if bat is None:
        return BatteryMetrics(
            percent=None,
            charging=None,
            time_left=None,
            power_plugged=None,
            cycle_count=None,
            power_source=None,
        )
    return BatteryMetrics(
        percent=round(bat.percent, 1),
        charging=bat.power_plugged and bat.percent < 100,
        time_left=bat.secsleft if bat.secsleft > 0 else None,
        power_plugged=bat.power_plugged,
        cycle_count=_cycle_count_cached(),
        power_source=_power_source_cached(),
    )


def _cycle_count_cached() -> int | None:
    global _CYCLE_CACHE
    now = time.monotonic()
    if now - _CYCLE_CACHE[0] < _CYCLE_TTL:
        return _CYCLE_CACHE[1]
    value = _read_cycle_count()
    _CYCLE_CACHE = (now, value)
    return value


def _read_cycle_count() -> int | None:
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
    except Exception as exc:
        logger.debug("cycle count unavailable: %s", exc)
    return None


def _power_source_cached() -> str | None:
    global _SOURCE_CACHE
    now = time.monotonic()
    if now - _SOURCE_CACHE[0] < _SOURCE_TTL:
        return _SOURCE_CACHE[1]
    value = _read_power_source()
    _SOURCE_CACHE = (now, value)
    return value


def _read_power_source() -> str | None:
    """Returns 'battery' or 'ac', or None if pmset is unavailable."""
    try:
        result = subprocess.run(
            ["pmset", "-g", "ps"],
            capture_output=True, text=True, timeout=3,
        )
        first = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
        if "Battery Power" in first:
            return "battery"
        if "AC Power" in first:
            return "ac"
    except Exception as exc:
        logger.debug("power source unavailable: %s", exc)
    return None
