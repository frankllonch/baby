from __future__ import annotations

import json
import tempfile
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import AsyncClient

from models.ai import (
    AIAuditRecord,
    DraftRequest,
    MailClassification,
    MailLabel,
    MailMessage,
    MemoryData,
    MemoryWrite,
    TerminalRequest,
    ToolAvailability,
    ToolStatus,
)
from services.ai import audit as ai_audit
from services.ai import memory as mem_svc
from services.ai.tools.terminal import TerminalTool, _check_dangerous


# ── Provider status ───────────────────────────────────────────────────────────

async def test_providers_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/providers")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) >= 2
    for p in data:
        assert "name" in p
        assert "available" in p
        assert "base_url" in p
        assert "models" in p
        assert isinstance(p["models"], list)


async def test_providers_known_names(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/providers")
    names = {p["name"] for p in resp.json()}
    assert "ollama" in names
    assert "lmstudio" in names


# ── Tool status ───────────────────────────────────────────────────────────────

async def test_tools_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/tools")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    for t in data:
        assert "name" in t
        assert "description" in t
        assert "availability" in t
        assert t["availability"] in ("available", "degraded", "unavailable")


async def test_tools_all_expected_present(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/tools")
    names = {t["name"] for t in resp.json()}
    for expected in ("system", "filesystem", "developer", "mail", "calendar", "browser", "terminal"):
        assert expected in names, f"tool {expected!r} missing from /api/ai/tools"


# ── AI Audit ──────────────────────────────────────────────────────────────────

async def test_audit_endpoint_empty(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/audit")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_audit_record_shape() -> None:
    entry = ai_audit.record(
        task="test task",
        provider="ollama",
        model="llama3.2",
        tools_used=["system"],
        success=True,
        duration_ms=1234,
    )
    assert entry.task == "test task"
    assert entry.provider == "ollama"
    assert entry.model == "llama3.2"
    assert entry.tools_used == ["system"]
    assert entry.success is True
    assert entry.duration_ms == 1234
    assert entry.id is not None
    assert entry.timestamp is not None


def test_audit_get_recent_newest_first() -> None:
    ai_audit.record(task="first", provider="ollama", model="m", tools_used=[], success=True, duration_ms=1)
    ai_audit.record(task="second", provider="ollama", model="m", tools_used=[], success=True, duration_ms=1)
    recent = ai_audit.get_recent(limit=2)
    assert recent[0].task == "second"
    assert recent[1].task == "first"


# ── Local memory ──────────────────────────────────────────────────────────────

def test_memory_read_write_roundtrip(tmp_path: Path) -> None:
    mem_svc.setup_memory(str(tmp_path))
    data = mem_svc.read()
    assert isinstance(data, MemoryData)
    assert data.preferred_languages == []

    mem_svc.write(MemoryWrite(preferred_languages=["Python", "TypeScript"]))
    data2 = mem_svc.read()
    assert "Python" in data2.preferred_languages
    assert "TypeScript" in data2.preferred_languages


def test_memory_partial_update_preserves_other_fields(tmp_path: Path) -> None:
    mem_svc.setup_memory(str(tmp_path))
    mem_svc.write(MemoryWrite(
        preferred_languages=["Go"],
        favorite_tools=["git"],
    ))
    mem_svc.write(MemoryWrite(working_hours="09:00-18:00"))
    data = mem_svc.read()
    assert "Go" in data.preferred_languages
    assert "git" in data.favorite_tools
    assert data.working_hours == "09:00-18:00"


def test_memory_append_recent_tasks(tmp_path: Path) -> None:
    mem_svc.setup_memory(str(tmp_path))
    mem_svc.append_recent_task("check disk usage")
    mem_svc.append_recent_task("find large files")
    data = mem_svc.read()
    assert "find large files" in data.recent_tasks
    assert "check disk usage" in data.recent_tasks
    # newest first
    assert data.recent_tasks[0] == "find large files"


async def test_memory_get_endpoint(client: AsyncClient, tmp_path: Path) -> None:
    mem_svc.setup_memory(str(tmp_path))
    resp = await client.get("/api/ai/memory")
    assert resp.status_code == 200
    data = resp.json()
    assert "preferred_languages" in data
    assert "projects" in data
    assert "recent_tasks" in data


async def test_memory_patch_endpoint(client: AsyncClient, tmp_path: Path) -> None:
    mem_svc.setup_memory(str(tmp_path))
    resp = await client.patch(
        "/api/ai/memory",
        json={"preferred_languages": ["Rust"]},
    )
    assert resp.status_code == 200
    assert "Rust" in resp.json()["preferred_languages"]


# ── Terminal tool ─────────────────────────────────────────────────────────────

def test_terminal_dangerous_patterns() -> None:
    assert _check_dangerous("rm -rf /tmp/test")[0] is True
    assert _check_dangerous("sudo apt-get update")[0] is True
    assert _check_dangerous("dd if=/dev/zero of=/dev/sda")[0] is True
    assert _check_dangerous("ls -la /tmp")[0] is False
    assert _check_dangerous("echo hello world")[0] is False
    assert _check_dangerous("git status")[0] is False


async def test_terminal_safe_command_no_confirmation_needed() -> None:
    tool = TerminalTool()
    result = await tool.execute(TerminalRequest(command="echo hello", confirmed=False))
    assert result.requires_confirmation is False
    assert result.dangerous is False
    assert result.success is True
    assert "hello" in (result.output or "")


async def test_terminal_dangerous_command_blocked_without_confirmation() -> None:
    tool = TerminalTool()
    result = await tool.execute(TerminalRequest(command="rm -rf /tmp/nonexistent", confirmed=False))
    assert result.requires_confirmation is True
    assert result.dangerous is True
    assert result.success is None
    assert result.output is None


async def test_terminal_endpoint_safe(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/terminal", json={"command": "echo baby"})
    assert resp.status_code == 200
    data = resp.json()
    assert "command" in data
    assert data["command"] == "echo baby"
    assert data["requires_confirmation"] is False
    assert "baby" in (data.get("output") or "")


async def test_terminal_endpoint_dangerous_blocked(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/ai/terminal",
        json={"command": "sudo rm -rf /", "confirmed": False},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["requires_confirmation"] is True
    assert data["dangerous"] is True
    assert data["success"] is None


# ── Mail endpoint shape ───────────────────────────────────────────────────────

async def test_mail_inbox_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/mail/inbox")
    assert resp.status_code == 200
    data = resp.json()
    assert "total" in data
    assert "unread" in data
    assert "messages" in data
    assert isinstance(data["messages"], list)
    assert "mailboxes" in data


async def test_mail_draft_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/mail/draft", json={
        "to": "test@example.com",
        "subject": "Test draft",
        "body": "This is a test draft body.",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "created" in data
    assert "preview" in data
    assert data["preview"]["to"] == "test@example.com"
    assert data["preview"]["subject"] == "Test draft"
    assert "note" in data


async def test_mail_classify_requires_messages(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/mail/classify", json={
        "messages": [],
        "provider": "ollama",
        "model": "llama3.2",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["classifications"] == []


async def test_mail_classify_unknown_provider(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/mail/classify", json={
        "messages": [{"id": "1", "subject": "hi", "sender": "a@b.com",
                       "date_received": "today", "is_read": False}],
        "provider": "nonexistent_provider_xyz",
        "model": "anything",
    })
    assert resp.status_code == 422


# ── Calendar endpoint shape ───────────────────────────────────────────────────

async def test_calendar_endpoint_shape(client: AsyncClient) -> None:
    resp = await client.get("/api/ai/calendar")
    assert resp.status_code == 200
    data = resp.json()
    assert "calendars" in data
    assert "upcoming" in data
    assert isinstance(data["calendars"], list)
    assert isinstance(data["upcoming"], list)


# ── Chat endpoint validation ──────────────────────────────────────────────────

async def test_chat_unknown_provider(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/chat", json={
        "task": "test task",
        "tools": [],
        "provider": "nonexistent_xyz",
        "model": "any",
    })
    assert resp.status_code == 422


async def test_chat_unavailable_provider(client: AsyncClient) -> None:
    resp = await client.post("/api/ai/chat", json={
        "task": "test task",
        "tools": [],
        "provider": "ollama",
        "model": "any",
    })
    # Either 200 (if Ollama is running) or 503 (not running)
    assert resp.status_code in (200, 503)
