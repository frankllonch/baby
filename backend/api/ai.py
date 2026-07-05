from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from core.errors import ProviderError
from models.ai import (
    AIAuditRecord,
    CalendarSummary,
    ChatRequest,
    ChatResponse,
    DraftRequest,
    DraftResult,
    MailClassifyRequest,
    MailClassifyResponse,
    MailClassification,
    MailInboxSummary,
    MailLabel,
    MemoryData,
    MemoryWrite,
    ProviderInfo,
    TerminalRequest,
    TerminalResult,
    ToolStatus,
)
from models.ai import ModelInfo as AIModelInfo
from providers import provider_registry
from services.ai import audit as ai_audit
from services.ai import memory as mem_svc
from services.ai import orchestrator
from services.ai.tools.mail import MailTool
from services.ai.tools.calendar_tool import CalendarTool
from services.ai.tools.terminal import TerminalTool
from providers.base import CompletionRequest

router = APIRouter()
logger = logging.getLogger("baby.api.ai")

_mail_tool = MailTool()
_calendar_tool = CalendarTool()
_terminal_tool = TerminalTool()


# ── Provider status ───────────────────────────────────────────────────────────

@router.get("/providers", response_model=list[ProviderInfo])
async def list_providers() -> list[ProviderInfo]:
    """Return availability + model list for every registered AI provider."""
    results: list[ProviderInfo] = []
    for provider in provider_registry.all():
        available = await provider.is_available()
        models: list[AIModelInfo] = []
        if available:
            try:
                raw = await provider.list_models()
                models = [
                    AIModelInfo(
                        id=m.id, name=m.name,
                        family=m.family, size_bytes=m.size_bytes,
                        context_length=m.context_length,
                        quantization=m.quantization,
                    )
                    for m in raw
                ]
            except Exception as exc:
                logger.warning("list_models failed provider=%s: %s", provider.name, exc)
        results.append(ProviderInfo(
            name=provider.name,
            available=available,
            base_url=provider.base_url,
            models=models,
            reason=None if available else "unreachable",
        ))
    return results


# ── Tool status ───────────────────────────────────────────────────────────────

@router.get("/tools", response_model=list[ToolStatus])
async def list_tools() -> list[ToolStatus]:
    """Probe and return availability of all AI tools."""
    return await orchestrator.probe_tool_statuses()


# ── Chat / orchestration ──────────────────────────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Submit a task to the AI orchestrator.

    The orchestrator gathers context from the requested tools, then calls
    the specified provider/model with the grounded context and returns a
    structured response with a full tool-call audit trail.
    """
    try:
        return await orchestrator.run(request)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        logger.error("orchestrator error: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail=f"AI error: {exc}") from exc


# ── AI Audit log ──────────────────────────────────────────────────────────────

@router.get("/audit", response_model=list[AIAuditRecord])
async def get_audit(limit: int = 50) -> list[AIAuditRecord]:
    """Return recent AI task audit records, newest first."""
    return ai_audit.get_recent(limit=min(limit, 200))


# ── Local memory ──────────────────────────────────────────────────────────────

@router.get("/memory", response_model=MemoryData)
async def get_memory() -> MemoryData:
    """Read the current local AI memory."""
    return mem_svc.read()


@router.patch("/memory", response_model=MemoryData)
async def update_memory(update: MemoryWrite) -> MemoryData:
    """Partially update local AI memory. All writes are logged."""
    return mem_svc.write(update)


# ── Mail ──────────────────────────────────────────────────────────────────────

@router.get("/mail/inbox", response_model=MailInboxSummary)
async def mail_inbox(limit: int = 50) -> MailInboxSummary:
    """Read inbox from Apple Mail. Returns up to `limit` most recent messages across all accounts."""
    return await _mail_tool.read_inbox(limit=min(limit, 200))


@router.post("/mail/classify", response_model=MailClassifyResponse)
async def mail_classify(request: MailClassifyRequest) -> MailClassifyResponse:
    """
    Classify a list of mail messages using a local AI model.

    The model is asked to assign a label from the MailLabel enum to each message.
    No mail is read or sent automatically.
    """
    if not request.messages:
        return MailClassifyResponse(
            classifications=[], provider=request.provider, model=request.model
        )

    provider = provider_registry.get(request.provider)
    if provider is None:
        raise HTTPException(status_code=422, detail=f"Unknown provider: {request.provider}")
    if not await provider.is_available():
        raise HTTPException(status_code=503, detail=f"Provider {request.provider!r} is not reachable")

    labels = [e.value for e in MailLabel]
    messages_text = "\n".join(
        f"- id={m.id} subject={m.subject!r} from={m.sender!r}"
        for m in request.messages
    )
    prompt = (
        f"Classify each email into one of: {', '.join(labels)}.\n\n"
        f"For each email output exactly one line in this format:\n"
        f"<id>|<label>|<one-sentence reason>\n\n"
        f"Emails:\n{messages_text}"
    )

    try:
        completion = await provider.complete(CompletionRequest(
            model=request.model,
            prompt=prompt,
            system="You are an email classifier. Output only the structured lines requested.",
            temperature=0.1,
            max_tokens=1024,
        ))
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    classifications: list[MailClassification] = []
    id_map = {m.id: m for m in request.messages}
    valid_labels = {e.value: e for e in MailLabel}

    for line in completion.content.strip().splitlines():
        parts = line.strip().split("|", 2)
        if len(parts) < 2:
            continue
        msg_id, label_str = parts[0].strip(), parts[1].strip()
        reason = parts[2].strip() if len(parts) > 2 else ""
        label = valid_labels.get(label_str, MailLabel.OTHER)
        msg = id_map.get(msg_id)
        if msg:
            classifications.append(MailClassification(
                message_id=msg_id,
                subject=msg.subject,
                label=label,
                reason=reason,
            ))

    return MailClassifyResponse(
        classifications=classifications,
        provider=request.provider,
        model=request.model,
    )


@router.post("/mail/draft", response_model=DraftResult)
async def mail_draft(request: DraftRequest) -> DraftResult:
    """
    Create a draft in Apple Mail for user review.

    The draft is opened in Mail.app.  It is NEVER sent automatically.
    The user must review and send it manually from Mail.app.
    """
    return await _mail_tool.create_draft(request)


# ── Calendar ──────────────────────────────────────────────────────────────────

@router.get("/calendar", response_model=CalendarSummary)
async def calendar_summary(days: int = 7) -> CalendarSummary:
    """Return upcoming calendar events for the next `days` days."""
    return await _calendar_tool.get_summary(days=min(days, 30))


# ── Terminal ──────────────────────────────────────────────────────────────────

@router.post("/terminal", response_model=TerminalResult)
async def terminal_run(request: TerminalRequest) -> TerminalResult:
    """
    Execute a shell command.

    Dangerous commands (rm -rf, sudo, dd, etc.) return
    ``requires_confirmation=true`` without executing unless
    ``confirmed=true`` is set in the request body.

    The executed command is always logged.
    """
    return await _terminal_tool.execute(request)
