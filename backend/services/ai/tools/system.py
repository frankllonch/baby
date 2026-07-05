from __future__ import annotations

import logging
from typing import Any

from models.ai import ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase
from services.metrics.collector import collect_snapshot

logger = logging.getLogger("baby.ai.tools.system")


class SystemTool(ToolBase):
    """
    Returns a snapshot of current machine state.

    Reuses the existing metrics collector — no duplicate psutil calls.
    """

    @property
    def name(self) -> str:
        return "system"

    @property
    def description(self) -> str:
        return "CPU, RAM, disk, network, battery, GPU, and top processes"

    async def status(self) -> ToolStatus:
        return self._available()

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        try:
            snap = await collect_snapshot()
            if not snap:
                return {"error": "metrics collector returned empty snapshot"}
            return {
                "cpu": snap.get("cpu", {}),
                "memory": snap.get("memory", {}),
                "disk": snap.get("disk", {}),
                "network": snap.get("network", {}),
                "battery": snap.get("battery", {}),
                "gpu": snap.get("gpu", {}),
                "top_processes_cpu": snap.get("processes", [])[:10],
                "top_processes_mem": snap.get("processes_by_mem", [])[:10],
            }
        except Exception as exc:
            logger.warning("SystemTool.gather_context failed: %s", exc)
            return {"error": str(exc)}
