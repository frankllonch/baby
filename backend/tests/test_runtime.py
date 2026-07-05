from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from httpx import AsyncClient

from models.runtime import RuntimePrefs, RuntimePrefsUpdate


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def isolated_runtime(tmp_path: Path) -> None:
    """Point all runtime services at a temporary directory for each test."""
    from services.runtime import audit_store, preferences as prefs_svc

    audit_store.setup_audit_store(str(tmp_path))
    prefs_svc.setup_preferences(str(tmp_path))


# ── Preferences ───────────────────────────────────────────────────────────────

def test_prefs_defaults() -> None:
    from services.runtime import preferences as prefs_svc
    prefs = prefs_svc.read()
    assert prefs.selected_provider == "ollama"
    assert prefs.selected_model == ""
    assert prefs.default_provider is None


def test_prefs_write_and_read() -> None:
    from services.runtime import preferences as prefs_svc
    prefs_svc.write(RuntimePrefsUpdate(selected_provider="lmstudio", selected_model="mistral-7b"))
    prefs = prefs_svc.read()
    assert prefs.selected_provider == "lmstudio"
    assert prefs.selected_model == "mistral-7b"


def test_prefs_partial_update() -> None:
    from services.runtime import preferences as prefs_svc
    prefs_svc.write(RuntimePrefsUpdate(selected_provider="lmstudio", selected_model="mistral"))
    prefs_svc.write(RuntimePrefsUpdate(selected_model="llama3"))
    prefs = prefs_svc.read()
    # Provider unchanged, only model updated
    assert prefs.selected_provider == "lmstudio"
    assert prefs.selected_model == "llama3"


def test_prefs_survives_write_error(tmp_path: Path, monkeypatch) -> None:
    """Corrupt the prefs file — read() must return defaults, not raise."""
    from services.runtime import preferences as prefs_svc
    path = tmp_path / "preferences.json"
    path.write_text("not json {{{")
    prefs = prefs_svc.read()
    assert isinstance(prefs, RuntimePrefs)


# ── Preferences API ───────────────────────────────────────────────────────────

async def test_get_prefs_endpoint(client: AsyncClient) -> None:
    resp = await client.get("/api/runtime/prefs")
    assert resp.status_code == 200
    data = resp.json()
    assert "selected_provider" in data
    assert "selected_model" in data
    assert "updated_at" in data


async def test_put_prefs_endpoint(client: AsyncClient) -> None:
    resp = await client.put(
        "/api/runtime/prefs",
        json={"selected_provider": "ollama", "selected_model": "llama3.2:latest"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["selected_provider"] == "ollama"
    assert data["selected_model"] == "llama3.2:latest"


async def test_put_prefs_partial(client: AsyncClient) -> None:
    await client.put("/api/runtime/prefs", json={"selected_provider": "lmstudio", "selected_model": "mistral"})
    resp = await client.put("/api/runtime/prefs", json={"selected_model": "llama3"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["selected_provider"] == "lmstudio"
    assert data["selected_model"] == "llama3"


# ── Startup endpoint ──────────────────────────────────────────────────────────

async def test_startup_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/runtime/startup")
    assert resp.status_code == 200
    data = resp.json()
    assert "ok" in data
    assert "ai_available" in data
    assert "checks" in data
    assert "probe_ms" in data
    assert isinstance(data["checks"], list)
    assert len(data["checks"]) > 0


async def test_startup_checks_have_required_fields(client: AsyncClient) -> None:
    resp = await client.get("/api/runtime/startup")
    for check in resp.json()["checks"]:
        assert "name" in check
        assert "ok" in check
        assert "message" in check


async def test_startup_checks_known_services(client: AsyncClient) -> None:
    resp = await client.get("/api/runtime/startup")
    names = {c["name"] for c in resp.json()["checks"]}
    assert "ollama" in names
    assert "docker" in names
    assert "data_dir" in names


# ── Audit store ───────────────────────────────────────────────────────────────

def test_audit_store_ai_roundtrip(tmp_path: Path) -> None:
    from services.runtime.audit_store import append_ai_audit, load_ai_audit

    record = {
        "id":          "test-id-1",
        "timestamp":   "2026-07-01T10:00:00+00:00",
        "task":        "summarise disk usage",
        "provider":    "ollama",
        "model":       "llama3.2:latest",
        "tools_used":  ["system", "filesystem"],
        "success":     True,
        "duration_ms": 1234,
        "error":       None,
    }
    append_ai_audit(record)

    rows = load_ai_audit(limit=10)
    assert len(rows) == 1
    assert rows[0]["task"] == "summarise disk usage"
    assert rows[0]["tools_used"] == ["system", "filesystem"]
    assert rows[0]["success"] is True


def test_audit_store_maintenance_roundtrip(tmp_path: Path) -> None:
    from services.runtime.audit_store import append_maintenance_audit, load_maintenance_audit

    record = {
        "id":            "maint-id-1",
        "timestamp":     "2026-07-01T10:01:00+00:00",
        "action_id":     "brew_cleanup",
        "operation":     "homebrew cleanup",
        "confirmed":     True,
        "preview_shown": True,
        "success":       True,
        "metrics":       None,
        "error":         None,
    }
    append_maintenance_audit(record)

    rows = load_maintenance_audit(limit=10)
    assert len(rows) == 1
    assert rows[0]["action_id"] == "brew_cleanup"
    assert rows[0]["confirmed"] is True


def test_audit_store_dedup(tmp_path: Path) -> None:
    """INSERT OR IGNORE prevents duplicate rows on repeated writes."""
    from services.runtime.audit_store import append_ai_audit, load_ai_audit

    record = {
        "id": "dup-id", "timestamp": "2026-07-01T10:00:00+00:00",
        "task": "test", "provider": "ollama", "model": "x",
        "tools_used": [], "success": True, "duration_ms": 1, "error": None,
    }
    append_ai_audit(record)
    append_ai_audit(record)

    rows = load_ai_audit()
    assert sum(1 for r in rows if r["id"] == "dup-id") == 1


def test_ai_audit_seeded_into_deque() -> None:
    """seed_from_store() should populate the in-memory deque."""
    from services.runtime.audit_store import append_ai_audit
    from services.ai import audit as ai_audit
    from collections import deque

    # Reset the deque
    ai_audit._log = deque(maxlen=200)

    append_ai_audit({
        "id": "seed-1", "timestamp": "2026-07-01T09:00:00+00:00",
        "task": "seed test", "provider": "ollama", "model": "llama3",
        "tools_used": ["system"], "success": True, "duration_ms": 500, "error": None,
    })
    ai_audit.seed_from_store()

    recent = ai_audit.get_recent(limit=5)
    assert any(r.task == "seed test" for r in recent)
