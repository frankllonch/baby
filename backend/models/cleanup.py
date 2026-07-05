from __future__ import annotations

from datetime import datetime
from enum import Enum
from pydantic import BaseModel


# ── Capability probe ──────────────────────────────────────────────────────────

class MaintenanceCapabilityStatus(str, Enum):
    AVAILABLE = "available"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class MaintenanceCapability(BaseModel):
    action_id: str
    label: str
    tool: str
    status: MaintenanceCapabilityStatus
    reason: str | None = None
    supports_preview: bool
    is_destructive: bool


# ── Preview ───────────────────────────────────────────────────────────────────

class ActionPreview(BaseModel):
    action_id: str
    label: str
    command_display: str
    estimated_space_bytes: int | None = None
    details: list[str]
    warning: str | None = None


# ── Execution ─────────────────────────────────────────────────────────────────

class CleanupMetrics(BaseModel):
    before_bytes: int | None = None
    after_bytes: int | None = None
    recovered_bytes: int | None = None


class ExecutionResult(BaseModel):
    success: bool
    action_id: str
    operation: str
    message: str
    output: str
    metrics: CleanupMetrics
    duration_seconds: float


# ── Audit ─────────────────────────────────────────────────────────────────────

class AuditRecord(BaseModel):
    id: str
    timestamp: datetime
    action_id: str
    operation: str
    confirmed: bool
    success: bool | None = None
    preview_shown: bool
    metrics: CleanupMetrics | None = None
    error: str | None = None


# ── Discovery: huge folders ───────────────────────────────────────────────────

class HugeFolder(BaseModel):
    path: str
    size_bytes: int
    item_count: int | None = None


class HugeFolderScan(BaseModel):
    root_path: str
    results: list[HugeFolder]
    total_scanned_bytes: int
    min_size_bytes: int
    scan_duration_seconds: float


# ── Discovery: duplicate files ────────────────────────────────────────────────

class DuplicateGroup(BaseModel):
    size_bytes: int
    files: list[str]
    total_wasted_bytes: int


class DuplicateScan(BaseModel):
    root_path: str
    groups: list[DuplicateGroup]
    total_wasted_bytes: int
    files_scanned: int
    scan_duration_seconds: float


# ── Request models ────────────────────────────────────────────────────────────

class ConfirmationRequest(BaseModel):
    confirmed: bool


class HugeFolderRequest(BaseModel):
    path: str = "~"
    min_size_gb: float = 0.1
    max_depth: int = 4
    top_n: int = 20


class DuplicateScanRequest(BaseModel):
    path: str = "~/Downloads"
    min_size_mb: float = 1.0
    max_files: int = 5000


# ── Legacy (kept for backward compat with /api/cleanup/* endpoints) ───────────

class CleanupResult(BaseModel):
    success: bool
    operation: str
    reclaimed_bytes: int | None
    message: str
    output: str
