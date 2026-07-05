from __future__ import annotations

from dataclasses import dataclass, field
from pydantic import BaseModel


class ProcessInfo(BaseModel):
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    memory_percent: float = 0.0
    status: str
    username: str
    runtime_seconds: float | None
    icon: str | None


@dataclass
class ProcessSnapshot:
    """Holds both CPU- and RAM-ranked process lists from a single scan."""
    by_cpu: list[ProcessInfo] = field(default_factory=list)
    by_mem: list[ProcessInfo] = field(default_factory=list)
