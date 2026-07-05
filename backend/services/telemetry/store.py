from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

import aiosqlite

from models.telemetry import MetricSample, TelemetryRange, TelemetryStatus, TimePoint

logger = logging.getLogger("baby.telemetry.store")

_DB_PATH: Path | None = None

# Public series name → DB column name
SERIES_MAP: dict[str, str] = {
    "cpu":         "cpu_pct",
    "mem":         "mem_pct",
    "swap":        "swap_pct",
    "disk":        "disk_pct",
    "disk_read":   "disk_read_bps",
    "disk_write":  "disk_write_bps",
    "net_recv":    "net_recv_bps",
    "net_sent":    "net_sent_bps",
    "battery":     "battery_pct",
}

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS metric_samples (
    ts             INTEGER NOT NULL,
    cpu_pct        REAL,
    mem_pct        REAL,
    swap_pct       REAL,
    disk_pct       REAL,
    disk_read_bps  REAL,
    disk_write_bps REAL,
    net_recv_bps   REAL,
    net_sent_bps   REAL,
    battery_pct    REAL
)
"""

_CREATE_INDEX = "CREATE INDEX IF NOT EXISTS idx_ts ON metric_samples(ts)"

_INSERT = """
INSERT INTO metric_samples
    (ts, cpu_pct, mem_pct, swap_pct, disk_pct,
     disk_read_bps, disk_write_bps, net_recv_bps, net_sent_bps, battery_pct)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
"""


def setup_store(db_path: str) -> None:
    """
    Synchronously initialise the SQLite store.

    Called once at startup, before any async work, so the schema is
    guaranteed to exist by the time request handlers run.
    """
    global _DB_PATH
    _DB_PATH = Path(db_path)
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(_DB_PATH))
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(_CREATE_TABLE)
        conn.execute(_CREATE_INDEX)
        conn.commit()
    finally:
        conn.close()

    logger.info("telemetry store ready  path=%s", _DB_PATH)


async def write_sample(sample: MetricSample) -> None:
    assert _DB_PATH is not None, "store not initialised"
    async with aiosqlite.connect(str(_DB_PATH)) as db:
        await db.execute(_INSERT, (
            sample.ts, sample.cpu_pct, sample.mem_pct, sample.swap_pct,
            sample.disk_pct, sample.disk_read_bps, sample.disk_write_bps,
            sample.net_recv_bps, sample.net_sent_bps, sample.battery_pct,
        ))
        await db.commit()


async def query_range(
    from_ts: int,
    to_ts: int,
    step: int,
    series: list[str],
) -> dict[str, list[TimePoint]]:
    assert _DB_PATH is not None
    valid = [s for s in series if s in SERIES_MAP]
    if not valid:
        return {}

    col_exprs = ", ".join(
        f"AVG({SERIES_MAP[s]}) as {s}" for s in valid
    )
    sql = f"""
        SELECT
            CAST(ROUND(CAST(ts AS REAL) / :step) * :step AS INTEGER) as bucket,
            {col_exprs}
        FROM metric_samples
        WHERE ts >= :from_ts AND ts <= :to_ts
        GROUP BY bucket
        ORDER BY bucket
    """

    result: dict[str, list[TimePoint]] = {s: [] for s in valid}

    async with aiosqlite.connect(str(_DB_PATH)) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            sql, {"step": step, "from_ts": from_ts, "to_ts": to_ts}
        ) as cur:
            async for row in cur:
                bucket = int(row["bucket"])
                for s in valid:
                    raw = row[s]
                    result[s].append(
                        TimePoint(ts=bucket, v=round(float(raw), 2) if raw is not None else None)
                    )

    return result


async def prune(older_than_ts: int) -> int:
    """Delete rows older than the given timestamp. Returns row count deleted."""
    assert _DB_PATH is not None
    async with aiosqlite.connect(str(_DB_PATH)) as db:
        cur = await db.execute(
            "DELETE FROM metric_samples WHERE ts < ?", (older_than_ts,)
        )
        await db.commit()
        deleted = cur.rowcount
    if deleted:
        logger.info("telemetry prune deleted=%d rows older_than=%d", deleted, older_than_ts)
    return deleted


async def get_status(retention_days: int, telemetry_interval: float) -> TelemetryStatus:
    assert _DB_PATH is not None
    async with aiosqlite.connect(str(_DB_PATH)) as db:
        async with db.execute(
            "SELECT COUNT(*) as rows, MIN(ts) as oldest, MAX(ts) as newest "
            "FROM metric_samples"
        ) as cur:
            row = await cur.fetchone()
    rows = row[0] if row else 0
    oldest = row[1] if row and row[1] else None
    newest = row[2] if row and row[2] else None
    db_size = _DB_PATH.stat().st_size if _DB_PATH.exists() else 0

    return TelemetryStatus(
        rows=rows,
        oldest_ts=oldest,
        newest_ts=newest,
        db_size_bytes=db_size,
        retention_days=retention_days,
        telemetry_interval=telemetry_interval,
    )
