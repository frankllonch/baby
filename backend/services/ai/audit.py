from __future__ import annotations

import logging
import uuid
from collections import deque
from datetime import datetime, timezone

from models.ai import AIAuditRecord

logger = logging.getLogger("baby.ai.audit")

_MAX_RECORDS = 200
_log: deque[AIAuditRecord] = deque(maxlen=_MAX_RECORDS)
_store_ready = False


def seed_from_store(limit: int = _MAX_RECORDS) -> None:
    """
    Populate the in-memory deque from the persistent audit DB.
    Called once at startup so get_recent() returns history from previous runs.
    """
    global _store_ready
    try:
        from services.runtime.audit_store import load_ai_audit
        rows = load_ai_audit(limit=limit)
        for row in reversed(rows):  # oldest first so deque ordering is correct
            _log.append(AIAuditRecord.model_validate({
                **row,
                "timestamp": datetime.fromisoformat(row["timestamp"]),
            }))
        _store_ready = True
        logger.info("ai audit seeded records=%d from store", len(rows))
    except Exception as exc:
        logger.warning("ai audit seed failed (store may not be ready): %s", exc)


def record(
    *,
    task: str,
    provider: str,
    model: str,
    tools_used: list[str],
    success: bool,
    duration_ms: int,
    error: str | None = None,
) -> AIAuditRecord:
    entry = AIAuditRecord(
        id=str(uuid.uuid4()),
        timestamp=datetime.now(tz=timezone.utc),
        task=task,
        provider=provider,
        model=model,
        tools_used=tools_used,
        success=success,
        duration_ms=duration_ms,
        error=error,
    )
    _log.append(entry)

    # Persist — best-effort; never raise into the caller
    try:
        from services.runtime.audit_store import append_ai_audit
        append_ai_audit({
            "id":          entry.id,
            "timestamp":   entry.timestamp.isoformat(),
            "task":        entry.task,
            "provider":    entry.provider,
            "model":       entry.model,
            "tools_used":  entry.tools_used,
            "success":     entry.success,
            "duration_ms": entry.duration_ms,
            "error":       entry.error,
        })
    except Exception as exc:
        logger.warning("ai audit persist failed: %s", exc)

    logger.info(
        "ai-audit task=%r provider=%s model=%s tools=%s success=%s duration_ms=%d",
        task[:60], provider, model, tools_used, success, duration_ms,
    )
    return entry


def get_recent(limit: int = 50) -> list[AIAuditRecord]:
    records = list(_log)
    records.reverse()
    return records[:limit]
