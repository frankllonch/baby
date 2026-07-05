from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ── Provider / model discovery ────────────────────────────────────────────────

class ModelInfo(BaseModel):
    id: str
    name: str
    family: str | None = None
    size_bytes: int | None = None
    context_length: int | None = None
    quantization: str | None = None


class ProviderInfo(BaseModel):
    name: str
    available: bool
    base_url: str
    models: list[ModelInfo] = []
    reason: str | None = None


# ── Tool system ───────────────────────────────────────────────────────────────

class ToolAvailability(str, Enum):
    AVAILABLE   = "available"
    DEGRADED    = "degraded"
    UNAVAILABLE = "unavailable"


class ToolStatus(BaseModel):
    name: str
    description: str
    availability: ToolAvailability
    reason: str | None = None


class ToolCallRecord(BaseModel):
    tool: str
    input_summary: str
    output_summary: str
    success: bool
    duration_ms: int
    error: str | None = None


# ── Orchestrator request / response ───────────────────────────────────────────

class ChatRequest(BaseModel):
    task: str
    tools: list[str] = Field(default_factory=list)
    provider: str = "ollama"
    model: str


class ChatResponse(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    task: str
    tool_calls: list[ToolCallRecord] = Field(default_factory=list)
    provider: str
    model: str
    response: str
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )
    duration_ms: int


# ── AI Audit ──────────────────────────────────────────────────────────────────

class AIAuditRecord(BaseModel):
    id: str
    timestamp: datetime
    task: str
    provider: str
    model: str
    tools_used: list[str]
    success: bool
    duration_ms: int
    error: str | None = None


# ── Local memory ──────────────────────────────────────────────────────────────

class MemoryData(BaseModel):
    preferred_languages: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    common_folders: list[str] = Field(default_factory=list)
    favorite_tools: list[str] = Field(default_factory=list)
    working_hours: str = ""
    recent_tasks: list[str] = Field(default_factory=list)


class MemoryWrite(BaseModel):
    """Partial update — only fields provided are updated."""
    preferred_languages: list[str] | None = None
    projects: list[str] | None = None
    common_folders: list[str] | None = None
    favorite_tools: list[str] | None = None
    working_hours: str | None = None
    recent_tasks: list[str] | None = None


# ── Mail ─────────────────────────────────────────────────────────────────────

class MailLabel(str, Enum):
    IMPORTANT  = "Important"
    INVOICE    = "Invoice"
    NEWSLETTER = "Newsletter"
    SPAM       = "Spam"
    PERSONAL   = "Personal"
    WORK       = "Work"
    URGENT     = "Urgent"
    OTHER      = "Other"


class MailMessage(BaseModel):
    id: str
    subject: str
    sender: str
    date_received: str
    is_read: bool
    mailbox: str = "inbox"
    snippet: str = ""


class MailInboxSummary(BaseModel):
    total: int
    unread: int
    messages: list[MailMessage] = Field(default_factory=list)
    mailboxes: list[str] = Field(default_factory=list)


class MailClassification(BaseModel):
    message_id: str
    subject: str
    label: MailLabel
    reason: str


class MailClassifyRequest(BaseModel):
    messages: list[MailMessage]
    provider: str = "ollama"
    model: str


class MailClassifyResponse(BaseModel):
    classifications: list[MailClassification]
    provider: str
    model: str


class DraftRequest(BaseModel):
    to: str
    subject: str
    body: str
    in_reply_to_id: str | None = None


class DraftResult(BaseModel):
    created: bool
    draft_id: str | None = None
    preview: DraftRequest
    note: str = ""


# ── Calendar ──────────────────────────────────────────────────────────────────

class CalendarEvent(BaseModel):
    title: str
    start: str
    end: str | None = None
    calendar: str
    location: str | None = None


class CalendarSummary(BaseModel):
    calendars: list[str] = Field(default_factory=list)
    upcoming: list[CalendarEvent] = Field(default_factory=list)
    availability: ToolAvailability = ToolAvailability.AVAILABLE
    reason: str | None = None


# ── Terminal ──────────────────────────────────────────────────────────────────

class TerminalRequest(BaseModel):
    command: str
    confirmed: bool = False


class TerminalResult(BaseModel):
    command: str
    dangerous: bool
    dangerous_reason: str | None = None
    requires_confirmation: bool
    output: str | None = None
    success: bool | None = None
