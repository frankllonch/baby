from __future__ import annotations

import pytest
from httpx import AsyncClient


# ── Capabilities ──────────────────────────────────────────────────────────────

async def test_capabilities_returns_list(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/capabilities")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


async def test_capabilities_all_actions_present(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/capabilities")
    assert resp.status_code == 200
    ids = {item["action_id"] for item in resp.json()}
    assert ids == {"homebrew", "docker", "uv", "pip", "npm", "trash"}


async def test_capabilities_valid_status_values(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/capabilities")
    valid = {"available", "degraded", "unavailable"}
    for cap in resp.json():
        assert cap["status"] in valid, f"bad status for {cap['action_id']}: {cap['status']}"


async def test_capabilities_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/capabilities")
    for cap in resp.json():
        assert "action_id" in cap
        assert "label" in cap
        assert "tool" in cap
        assert "status" in cap
        assert "supports_preview" in cap
        assert "is_destructive" in cap


# ── Preview ───────────────────────────────────────────────────────────────────

async def test_preview_shape_homebrew(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/homebrew/preview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["action_id"] == "homebrew"
    assert "command_display" in data
    assert isinstance(data["details"], list)


async def test_preview_shape_docker(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/docker/preview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["action_id"] == "docker"
    assert isinstance(data["details"], list)
    assert "command_display" in data


async def test_preview_shape_trash(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/trash/preview")
    assert resp.status_code == 200
    data = resp.json()
    assert data["action_id"] == "trash"
    assert isinstance(data["details"], list)


async def test_preview_all_actions_ok(client: AsyncClient) -> None:
    for action_id in ("homebrew", "docker", "uv", "pip", "npm", "trash"):
        resp = await client.get(f"/api/maintenance/{action_id}/preview")
        assert resp.status_code == 200, f"preview failed for {action_id}"
        data = resp.json()
        assert data["action_id"] == action_id


async def test_preview_unknown_action_404(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/unknown_tool/preview")
    assert resp.status_code == 404


# ── Execute ───────────────────────────────────────────────────────────────────

async def test_execute_requires_confirmed_true(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/maintenance/uv/execute",
        json={"confirmed": False},
    )
    assert resp.status_code == 400


async def test_execute_requires_body(client: AsyncClient) -> None:
    resp = await client.post("/api/maintenance/uv/execute", content=b"")
    assert resp.status_code == 422


async def test_execute_unknown_action_404(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/maintenance/nonexistent/execute",
        json={"confirmed": True},
    )
    assert resp.status_code == 404


async def test_execute_result_shape(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/maintenance/pip/execute",
        json={"confirmed": True},
    )
    # pip may or may not be installed — either way, shape must be valid
    assert resp.status_code == 200
    data = resp.json()
    assert "success" in data
    assert data["action_id"] == "pip"
    assert "operation" in data
    assert "message" in data
    assert "output" in data
    assert "metrics" in data
    assert "duration_seconds" in data


# ── Audit log ─────────────────────────────────────────────────────────────────

async def test_audit_returns_list(client: AsyncClient) -> None:
    resp = await client.get("/api/maintenance/audit")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_audit_record_shape_after_execute(client: AsyncClient) -> None:
    await client.post(
        "/api/maintenance/pip/execute",
        json={"confirmed": True},
    )
    resp = await client.get("/api/maintenance/audit")
    records = resp.json()
    assert len(records) >= 1
    rec = records[0]
    assert "id" in rec
    assert "timestamp" in rec
    assert "action_id" in rec
    assert "confirmed" in rec
    assert "preview_shown" in rec
    assert "success" in rec


async def test_audit_unconfirmed_not_logged(client: AsyncClient) -> None:
    before = (await client.get("/api/maintenance/audit")).json()
    before_count = len(before)
    await client.post("/api/maintenance/pip/execute", json={"confirmed": False})
    after = (await client.get("/api/maintenance/audit")).json()
    assert len(after) == before_count


# ── Discovery: huge folders ───────────────────────────────────────────────────

async def test_huge_folders_shape(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/maintenance/scan/huge-folders",
        json={"path": "~", "min_size_gb": 1.0, "max_depth": 2, "top_n": 5},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "root_path" in data
    assert "results" in data
    assert isinstance(data["results"], list)
    assert "min_size_bytes" in data
    assert "scan_duration_seconds" in data


async def test_huge_folders_each_result_shape(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/maintenance/scan/huge-folders",
        json={"path": "~", "min_size_gb": 100.0, "max_depth": 1},
    )
    assert resp.status_code == 200
    for folder in resp.json()["results"]:
        assert "path" in folder
        assert "size_bytes" in folder
        assert isinstance(folder["size_bytes"], int)


# ── Discovery: duplicates ─────────────────────────────────────────────────────

async def test_duplicate_scan_shape(client: AsyncClient) -> None:
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        resp = await client.post(
            "/api/maintenance/scan/duplicates",
            json={"path": tmp, "min_size_mb": 0.0, "max_files": 100},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert "root_path" in data
    assert "groups" in data
    assert isinstance(data["groups"], list)
    assert "total_wasted_bytes" in data
    assert "files_scanned" in data
    assert "scan_duration_seconds" in data


async def test_duplicate_scan_finds_duplicates(client: AsyncClient) -> None:
    import os
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        content = b"x" * 2048
        for name in ("a.bin", "b.bin", "c.bin"):
            with open(os.path.join(tmp, name), "wb") as f:
                f.write(content)
        resp = await client.post(
            "/api/maintenance/scan/duplicates",
            json={"path": tmp, "min_size_mb": 0.0, "max_files": 100},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["groups"]) == 1
    assert len(data["groups"][0]["files"]) == 3
