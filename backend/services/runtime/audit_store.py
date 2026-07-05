from __future__ import annotations

"""
Persistent SQLite audit store for AI and maintenance audit records.

Both tables are written synchronously (audit events are infrequent) with WAL
mode so concurrent reads never block.  The in-memory deques in each audit
module are seeded from this store on startup for zero-latency reads.
"""

import json
import logging
import sqlite3
from pathlib import Path
from typing import Any

logger = logging.getLogger("baby.runtime.audit_store")

_DB_PATH: Path | None = None

_CREATE_AI = """
CREATE TABLE IF NOT EXISTS ai_audit (
    id           TEXT PRIMARY KEY,
    timestamp    TEXT NOT NULL,
    task         TEXT NOT NULL,
    provider     TEXT NOT NULL,
    model        TEXT NOT NULL,
    tools_used   TEXT NOT NULL,
    success      INTEGER NOT NULL,
    duration_ms  INTEGER NOT NULL,
    error        TEXT
)
"""

_CREATE_MAINTENANCE = """
CREATE TABLE IF NOT EXISTS maintenance_audit (
    id            TEXT PRIMARY KEY,
    timestamp     TEXT NOT NULL,
    action_id     TEXT NOT NULL,
    operation     TEXT NOT NULL,
    confirmed     INTEGER NOT NULL,
    preview_shown INTEGER NOT NULL,
    success       INTEGER,
    metrics       TEXT,
    error         TEXT
)
"""

_CREATE_IDX_AI = "CREATE INDEX IF NOT EXISTS idx_ai_ts ON ai_audit(timestamp DESC)"
_CREATE_IDX_MA = "CREATE INDEX IF NOT EXISTS idx_ma_ts ON maintenance_audit(timestamp DESC)"


def setup_audit_store(data_dir: str) -> None:
    global _DB_PATH
    p = Path(data_dir).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    _DB_PATH = p / "audit.db"

    conn = sqlite3.connect(str(_DB_PATH))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(_CREATE_AI)
        conn.execute(_CREATE_MAINTENANCE)
        conn.execute(_CREATE_IDX_AI)
        conn.execute(_CREATE_IDX_MA)
        conn.commit()
    finally:
        conn.close()

    logger.info("audit store ready path=%s", _DB_PATH)


def _conn() -> sqlite3.Connection:
    assert _DB_PATH is not None, "audit store not initialised"
    return sqlite3.connect(str(_DB_PATH))


# ── AI audit ──────────────────────────────────────────────────────────────────

def append_ai_audit(record: dict[str, Any]) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO ai_audit "
            "(id, timestamp, task, provider, model, tools_used, success, duration_ms, error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record["id"],
                record["timestamp"],
                record["task"],
                record["provider"],
                record["model"],
                json.dumps(record["tools_used"]),
                1 if record["success"] else 0,
                record["duration_ms"],
                record.get("error"),
            ),
        )


def load_ai_audit(limit: int = 200) -> list[dict[str, Any]]:
    if _DB_PATH is None:
        return []
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM ai_audit ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        out.append({
            "id":          r["id"],
            "timestamp":   r["timestamp"],
            "task":        r["task"],
            "provider":    r["provider"],
            "model":       r["model"],
            "tools_used":  json.loads(r["tools_used"]),
            "success":     bool(r["success"]),
            "duration_ms": r["duration_ms"],
            "error":       r["error"],
        })
    return out


# ── Maintenance audit ─────────────────────────────────────────────────────────

def append_maintenance_audit(record: dict[str, Any]) -> None:
    metrics_json = None
    if record.get("metrics"):
        m = record["metrics"]
        metrics_json = json.dumps(m.model_dump() if hasattr(m, "model_dump") else m)
    with _conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO maintenance_audit "
            "(id, timestamp, action_id, operation, confirmed, preview_shown, success, metrics, error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                record["id"],
                record["timestamp"],
                record["action_id"],
                record["operation"],
                1 if record["confirmed"] else 0,
                1 if record["preview_shown"] else 0,
                (1 if record["success"] else 0) if record.get("success") is not None else None,
                metrics_json,
                record.get("error"),
            ),
        )


def load_maintenance_audit(limit: int = 200) -> list[dict[str, Any]]:
    if _DB_PATH is None:
        return []
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM maintenance_audit ORDER BY timestamp DESC LIMIT ?", (limit,)
        ).fetchall()
    out = []
    for r in rows:
        out.append({
            "id":            r["id"],
            "timestamp":     r["timestamp"],
            "action_id":     r["action_id"],
            "operation":     r["operation"],
            "confirmed":     bool(r["confirmed"]),
            "preview_shown": bool(r["preview_shown"]),
            "success":       bool(r["success"]) if r["success"] is not None else None,
            "metrics":       json.loads(r["metrics"]) if r["metrics"] else None,
            "error":         r["error"],
        })
    return out
