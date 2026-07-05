from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any

from core.errors import ProviderError
from models.ai import ChatRequest, ChatResponse, ToolCallRecord, ToolStatus
from providers import provider_registry
from providers.base import CompletionRequest
from services.ai import audit as ai_audit
from services.ai import memory as mem_svc
from services.ai.tools.system import SystemTool
from services.ai.tools.filesystem import FilesystemTool
from services.ai.tools.developer import DeveloperTool
from services.ai.tools.mail import MailTool
from services.ai.tools.calendar_tool import CalendarTool
from services.ai.tools.browser import BrowserTool
from services.ai.tools.terminal import TerminalTool

logger = logging.getLogger("baby.ai.orchestrator")

# ── Tool registry ─────────────────────────────────────────────────────────────

_TOOLS = {
    "system":      SystemTool(),
    "filesystem":  FilesystemTool(),
    "developer":   DeveloperTool(),
    "mail":        MailTool(),
    "calendar":    CalendarTool(),
    "browser":     BrowserTool(),
    "terminal":    TerminalTool(),
}


def get_all_tool_statuses() -> list[ToolStatus]:
    """Return status objects for all registered tools (sync; no probing)."""
    from models.ai import ToolAvailability
    statuses = []
    for name, tool in _TOOLS.items():
        statuses.append(ToolStatus(
            name=tool.name,
            description=tool.description,
            availability=ToolAvailability.AVAILABLE,
        ))
    return statuses


async def probe_tool_statuses() -> list[ToolStatus]:
    """Probe all tools concurrently — use for the /tools endpoint."""
    statuses = await asyncio.gather(
        *[t.status() for t in _TOOLS.values()],
        return_exceptions=True,
    )
    results: list[ToolStatus] = []
    for i, (name, tool) in enumerate(_TOOLS.items()):
        s = statuses[i]
        if isinstance(s, ToolStatus):
            results.append(s)
        else:
            from models.ai import ToolAvailability
            results.append(ToolStatus(
                name=name,
                description=tool.description,
                availability=ToolAvailability.DEGRADED,
                reason=str(s),
            ))
    return results


# ── Context building ──────────────────────────────────────────────────────────

_SYSTEM_PROMPT = """You are Baby — a local-first machine operations assistant.
You have been given structured context from real-time tools (not guessed).
Answer the user's task using the provided tool context.
Be precise, concise, and grounded in the data you see.
If relevant data is missing, say so clearly — do not guess.
Format responses in plain text or simple markdown."""


def _build_context_block(tool_name: str, data: dict[str, Any]) -> str:
    try:
        return f"[{tool_name.upper()} CONTEXT]\n{json.dumps(data, indent=2, default=str)}"
    except Exception:
        return f"[{tool_name.upper()} CONTEXT]\n<serialisation error>"


# ── Orchestrator ──────────────────────────────────────────────────────────────

async def run(request: ChatRequest) -> ChatResponse:
    """
    Main orchestration entry point.

    1. Gather structured context from all requested tools in parallel.
    2. Build a grounded system prompt with that context.
    3. Call the specified provider/model.
    4. Return a structured response with full tool call audit trail.
    """
    started = time.monotonic()

    # Validate provider
    provider = provider_registry.get(request.provider)
    if provider is None:
        raise ValueError(f"Unknown provider: {request.provider!r}")

    if not await provider.is_available():
        raise ProviderError(request.provider, "provider is not reachable")

    # ── Gather tool context ───────────────────────────────────────────────────
    tool_names = [t for t in request.tools if t in _TOOLS]
    unknown = [t for t in request.tools if t not in _TOOLS]
    if unknown:
        logger.warning("unknown tools requested: %s", unknown)

    async def _run_tool(name: str) -> tuple[str, dict[str, Any], float]:
        t0 = time.monotonic()
        try:
            data = await _TOOLS[name].gather_context()
        except Exception as exc:
            logger.warning("tool %s raised: %s", name, exc)
            data = {"error": str(exc)}
        return name, data, (time.monotonic() - t0) * 1000

    gathered = await asyncio.gather(*[_run_tool(n) for n in tool_names])

    tool_calls: list[ToolCallRecord] = []
    context_blocks: list[str] = []

    for name, data, duration_ms in gathered:
        has_error = "error" in data and len(data) == 1
        input_summary = f"gather_context(tool={name})"
        output_summary = (
            f"error: {data['error']}" if has_error
            else f"{len(data)} top-level keys"
        )
        tool_calls.append(ToolCallRecord(
            tool=name,
            input_summary=input_summary,
            output_summary=output_summary,
            success=not has_error,
            duration_ms=int(duration_ms),
            error=data.get("error") if has_error else None,
        ))
        if not has_error:
            context_blocks.append(_build_context_block(name, data))

    # ── Memory context (append if memory has data) ────────────────────────────
    try:
        mem = mem_svc.read()
        if any([mem.preferred_languages, mem.projects, mem.recent_tasks]):
            mem_block = _build_context_block("user_memory", mem.model_dump())
            context_blocks.append(mem_block)
    except Exception:
        pass

    # ── LLM call ─────────────────────────────────────────────────────────────
    context_str = "\n\n".join(context_blocks)
    system = _SYSTEM_PROMPT
    if context_str:
        system = system + "\n\n" + context_str

    completion = await provider.complete(CompletionRequest(
        model=request.model,
        prompt=request.task,
        system=system,
        temperature=0.3,
        max_tokens=2048,
    ))

    duration_ms = int((time.monotonic() - started) * 1000)

    # ── Audit + memory ────────────────────────────────────────────────────────
    mem_svc.append_recent_task(request.task)
    ai_audit.record(
        task=request.task,
        provider=request.provider,
        model=request.model,
        tools_used=tool_names,
        success=True,
        duration_ms=duration_ms,
    )

    return ChatResponse(
        task=request.task,
        tool_calls=tool_calls,
        provider=request.provider,
        model=request.model,
        response=completion.content,
        duration_ms=duration_ms,
    )
