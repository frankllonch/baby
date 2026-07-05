from __future__ import annotations

import tempfile
import time

import pytest
from httpx import AsyncClient

from models.telemetry import MetricSample
from services.telemetry import store


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_sample(ts: int, cpu: float = 50.0, mem: float = 60.0) -> MetricSample:
    return MetricSample(
        ts=ts,
        cpu_pct=cpu,
        mem_pct=mem,
        swap_pct=None,
        disk_pct=40.0,
        disk_read_bps=1_000_000.0,
        disk_write_bps=500_000.0,
        net_recv_bps=2_000_000.0,
        net_sent_bps=100_000.0,
        battery_pct=None,
    )


@pytest.fixture
async def tmp_store(tmp_path):
    """Provide an isolated store backed by a temp directory."""
    original = store._DB_PATH
    store.setup_store(str(tmp_path / "test.db"))
    yield tmp_path / "test.db"
    store._DB_PATH = original


# ── Model shape ───────────────────────────────────────────────────────────────

def test_metric_sample_fields() -> None:
    s = _make_sample(ts=1_000_000)
    assert s.ts == 1_000_000
    assert s.cpu_pct == 50.0
    assert s.battery_pct is None


def test_metric_sample_optional_nulls() -> None:
    s = MetricSample(
        ts=1, cpu_pct=10, mem_pct=20, disk_pct=30,
        disk_read_bps=0, disk_write_bps=0, net_recv_bps=0, net_sent_bps=0,
    )
    assert s.swap_pct is None
    assert s.battery_pct is None


# ── Store: write and query ────────────────────────────────────────────────────

async def test_write_and_read_back(tmp_store) -> None:
    now = int(time.time())
    await store.write_sample(_make_sample(ts=now, cpu=77.0, mem=88.0))

    rows = await store.query_range(now - 10, now + 10, step=1, series=["cpu", "mem"])
    assert "cpu" in rows
    assert len(rows["cpu"]) >= 1
    assert any(abs(p.v - 77.0) < 0.1 for p in rows["cpu"] if p.v is not None)


async def test_query_returns_buckets(tmp_store) -> None:
    now = int(time.time())
    for i in range(10):
        await store.write_sample(_make_sample(ts=now - i * 5, cpu=float(i * 10)))

    rows = await store.query_range(now - 60, now + 1, step=10, series=["cpu"])
    assert isinstance(rows["cpu"], list)
    assert len(rows["cpu"]) > 0


async def test_query_unknown_series_returns_empty(tmp_store) -> None:
    result = await store.query_range(0, int(time.time()), step=60, series=["nonexistent"])
    assert result == {}


async def test_timepoint_shape(tmp_store) -> None:
    now = int(time.time())
    await store.write_sample(_make_sample(ts=now))
    rows = await store.query_range(now - 5, now + 5, step=1, series=["cpu"])
    for pt in rows["cpu"]:
        assert hasattr(pt, "ts")
        assert hasattr(pt, "v")
        assert isinstance(pt.ts, int)


# ── Prune ─────────────────────────────────────────────────────────────────────

async def test_prune_removes_old_rows(tmp_store) -> None:
    old_ts = int(time.time()) - 10_000
    new_ts = int(time.time())
    await store.write_sample(_make_sample(ts=old_ts))
    await store.write_sample(_make_sample(ts=new_ts))

    deleted = await store.prune(older_than_ts=old_ts + 1)
    assert deleted == 1

    rows = await store.query_range(old_ts - 1, new_ts + 1, step=1, series=["cpu"])
    assert len(rows["cpu"]) == 1


async def test_prune_keeps_recent_rows(tmp_store) -> None:
    now = int(time.time())
    await store.write_sample(_make_sample(ts=now))
    deleted = await store.prune(older_than_ts=now - 100)
    assert deleted == 0


# ── Status ────────────────────────────────────────────────────────────────────

async def test_status_empty_store(tmp_store) -> None:
    status = await store.get_status(retention_days=30, telemetry_interval=5.0)
    assert status.rows == 0
    assert status.oldest_ts is None
    assert status.newest_ts is None
    assert status.retention_days == 30
    assert status.telemetry_interval == 5.0


async def test_status_after_writes(tmp_store) -> None:
    now = int(time.time())
    await store.write_sample(_make_sample(ts=now - 100))
    await store.write_sample(_make_sample(ts=now))

    status = await store.get_status(retention_days=30, telemetry_interval=5.0)
    assert status.rows == 2
    assert status.oldest_ts == now - 100
    assert status.newest_ts == now
    assert status.db_size_bytes > 0


# ── API endpoints ─────────────────────────────────────────────────────────────

async def test_telemetry_status_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/telemetry/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "rows" in data
    assert "retention_days" in data
    assert "telemetry_interval" in data
    assert "db_size_bytes" in data


async def test_telemetry_range_default(client: AsyncClient) -> None:
    resp = await client.get("/api/telemetry/range")
    assert resp.status_code == 200
    data = resp.json()
    assert "window" in data
    assert data["window"] == "1h"
    assert "from_ts" in data
    assert "to_ts" in data
    assert "step_seconds" in data
    assert "series" in data
    assert isinstance(data["series"], dict)


async def test_telemetry_range_all_windows(client: AsyncClient) -> None:
    for window in ("1h", "today", "7d", "30d"):
        resp = await client.get(f"/api/telemetry/range?window={window}")
        assert resp.status_code == 200, f"window {window} failed"
        data = resp.json()
        assert data["window"] == window
        assert data["step_seconds"] > 0


async def test_telemetry_range_series_filter(client: AsyncClient) -> None:
    resp = await client.get("/api/telemetry/range?series=cpu,disk")
    assert resp.status_code == 200
    series = resp.json()["series"]
    assert "cpu" in series or "disk" in series


async def test_telemetry_range_invalid_window(client: AsyncClient) -> None:
    resp = await client.get("/api/telemetry/range?window=bad")
    assert resp.status_code == 422


async def test_telemetry_series_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/telemetry/range?window=1h&series=cpu,mem")
    data = resp.json()
    for s_name, points in data["series"].items():
        assert isinstance(points, list)
        for pt in points:
            assert "ts" in pt
            assert "v" in pt
