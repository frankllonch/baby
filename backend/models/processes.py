from pydantic import BaseModel


class ProcessInfo(BaseModel):
    pid: int
    name: str
    cpu_percent: float
    memory_mb: float
    status: str
    username: str
    runtime_seconds: float | None
    icon: str | None
