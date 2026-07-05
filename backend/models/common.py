from __future__ import annotations

from enum import Enum
from pydantic import BaseModel


class CapabilityStatus(str, Enum):
    AVAILABLE = "available"
    DEGRADED = "degraded"      # present but returning partial data
    UNAVAILABLE = "unavailable"  # not supported on this hardware/OS


class CapabilityInfo(BaseModel):
    name: str
    status: CapabilityStatus
    reason: str | None = None


class ProviderStatus(BaseModel):
    name: str
    available: bool
    base_url: str
    reason: str | None = None
