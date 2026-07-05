from __future__ import annotations

import logging
import uuid
from collections import deque
from datetime import datetime, timezone

from models.cleanup import AuditRecord, CleanupMetrics

logger = logging.getLogger("baby.maintenance.audit")

_MAX_RECORDS = 200
_log: deque[AuditRecord] = deque(maxlen=_MAX_RECORDS)


def seed_from_store(limit: int = _MAX_RECORDS) -> None:
    """
    Populate the in-memory deque from the persistent audit DB.
    Called once at startup so get_recent() returns history from previous runs.
    """
    try:
        from services.runtime.audit_store import load_maintenance_audit
        rows = load_maintenance_audit(limit=limit)
        for row in reversed(rows):
            _log.append(AuditRecord.model_validate({
                **row,
                "timestamp": datetime.fromisoformat(row["timestamp"]),
            }))
        logger.info("maintenance audit seeded records=%d from store", len(rows))
    except Exception as exc:
        logger.warning("maintenance audit seed failed: %s", exc)


def record(
    *,
    action_id: str,
    operation: str,
    confirmed: bool,
    preview_shown: bool,
    success: bool | None = None,
    metrics: CleanupMetrics | None = None,
    error: str | None = None,
) -> AuditRecord:
    entry = AuditRecord(
        id=str(uuid.uuid4()),
        timestamp=datetime.now(tz=timezone.utc),
        action_id=action_id,
        operation=operation,
        confirmed=confirmed,
        preview_shown=preview_shown,
        success=success,
        metrics=metrics,
        error=error,
    )
    _log.append(entry)

    # Persist — best-effort; never raise into the caller
    try:
        from services.runtime.audit_store import append_maintenance_audit
        append_maintenance_audit({
            "id":            entry.id,
            "timestamp":     entry.timestamp.isoformat(),
            "action_id":     entry.action_id,
            "operation":     entry.operation,
            "confirmed":     entry.confirmed,
            "preview_shown": entry.preview_shown,
            "success":       entry.success,
            "metrics":       entry.metrics,
            "error":         entry.error,
        })
    except Exception as exc:
        logger.warning("maintenance audit persist failed: %s", exc)

    logger.info(
        "audit action_id=%s confirmed=%s success=%s",
        action_id, confirmed, success,
    )
    return entry


def get_recent(limit: int = 50) -> list[AuditRecord]:
    records = list(_log)
    records.reverse()
    return records[:limit]
