from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, HTTPException

from models.cleanup import (
    ActionPreview,
    AuditRecord,
    ConfirmationRequest,
    DuplicateScan,
    DuplicateScanRequest,
    ExecutionResult,
    HugeFolderRequest,
    HugeFolderScan,
    MaintenanceCapability,
)
from services.cleanup import docker, homebrew, npm, pip, trash, uv
from services.maintenance import audit as audit_svc
from services.maintenance import duplicates as dup_svc
from services.maintenance import huge_folders as hf_svc

router = APIRouter()
logger = logging.getLogger("baby.api.maintenance")

# Registry: action_id → (probe, preview, execute)
_REGISTRY = {
    "homebrew": (homebrew.probe, homebrew.preview, homebrew.execute),
    "docker":   (docker.probe,   docker.preview,   docker.execute),
    "uv":       (uv.probe,       uv.preview,       uv.execute),
    "pip":      (pip.probe,      pip.preview,       pip.execute),
    "npm":      (npm.probe,      npm.preview,       npm.execute),
    "trash":    (trash.probe,    trash.preview,     trash.execute),
}


@router.get("/capabilities", response_model=list[MaintenanceCapability])
async def list_capabilities() -> list[MaintenanceCapability]:
    """Probe all maintenance tools and return their availability status."""
    probes = [probe_fn() for probe_fn, _, _ in _REGISTRY.values()]
    results = await asyncio.gather(*probes, return_exceptions=True)
    caps: list[MaintenanceCapability] = []
    for r in results:
        if isinstance(r, MaintenanceCapability):
            caps.append(r)
        else:
            logger.warning("probe failed: %s", r)
    return caps


@router.get("/{action_id}/preview", response_model=ActionPreview)
async def get_preview(action_id: str) -> ActionPreview:
    """Return a safe inspection of what an action would do — no changes made."""
    if action_id not in _REGISTRY:
        raise HTTPException(status_code=404, detail=f"Unknown action: {action_id}")
    _, preview_fn, _ = _REGISTRY[action_id]
    return await preview_fn()


@router.post("/{action_id}/execute", response_model=ExecutionResult)
async def execute_action(action_id: str, req: ConfirmationRequest) -> ExecutionResult:
    """
    Execute a maintenance action.

    Requires ``confirmed: true`` in the request body — the UI must collect
    explicit confirmation before calling this endpoint.
    """
    if action_id not in _REGISTRY:
        raise HTTPException(status_code=404, detail=f"Unknown action: {action_id}")

    if not req.confirmed:
        raise HTTPException(
            status_code=400,
            detail="Action requires confirmed=true. Show preview to the user first.",
        )

    _, _, execute_fn = _REGISTRY[action_id]
    error: str | None = None
    result: ExecutionResult | None = None

    try:
        result = await execute_fn()
    except Exception as exc:
        error = str(exc)
        logger.error("maintenance execute error action_id=%s: %s", action_id, exc)
        raise HTTPException(status_code=500, detail=f"Execution error: {exc}") from exc
    finally:
        audit_svc.record(
            action_id=action_id,
            operation=result.operation if result else action_id,
            confirmed=True,
            preview_shown=True,
            success=result.success if result else None,
            metrics=result.metrics if result else None,
            error=error,
        )

    return result


@router.post("/scan/huge-folders", response_model=HugeFolderScan)
async def scan_huge_folders(req: HugeFolderRequest) -> HugeFolderScan:
    """
    Analysis-only scan for large directories.

    No files are deleted. Returns a ranked list of directories by disk usage.
    """
    return await hf_svc.scan(
        root=req.path,
        min_size_gb=req.min_size_gb,
        max_depth=req.max_depth,
        top_n=req.top_n,
    )


@router.post("/scan/duplicates", response_model=DuplicateScan)
async def scan_duplicates(req: DuplicateScanRequest) -> DuplicateScan:
    """
    Analysis-only duplicate file detection.

    Groups files by content hash. No files are deleted. Inspect before acting.
    """
    return await dup_svc.scan(
        root=req.path,
        min_size_mb=req.min_size_mb,
        max_files=req.max_files,
    )


@router.get("/audit", response_model=list[AuditRecord])
async def get_audit_log(limit: int = 50) -> list[AuditRecord]:
    """Return recent maintenance audit records, newest first."""
    return audit_svc.get_recent(limit=min(limit, 200))
