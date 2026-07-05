from __future__ import annotations

import logging
import re
from typing import Any

from models.ai import TerminalRequest, TerminalResult, ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase
from services.devenv.shell import run_cmd

logger = logging.getLogger("baby.ai.tools.terminal")

# Commands or patterns that require explicit confirmation before execution.
_DANGEROUS_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r'\brm\s+.*-[^\s]*[rRf]'), "recursive or forced file removal"),
    (re.compile(r'\bsudo\b'),               "elevated privileges"),
    (re.compile(r'\bdd\b'),                 "raw disk write (dd)"),
    (re.compile(r'\bmkfs\b'),               "filesystem formatting"),
    (re.compile(r'>\s*/dev/'),              "writing to device file"),
    (re.compile(r'\bchmod\b.*777'),         "world-writable permissions"),
    (re.compile(r'\bshred\b'),              "secure file deletion"),
    (re.compile(r'\bkillall\b'),            "kill all matching processes"),
    (re.compile(r'\blaunchctl\s+unload\b'), "unload system service"),
    (re.compile(r'\bnpm\s+publish\b'),      "publish to npm registry"),
    (re.compile(r'\bgit\s+push\s+.*-f'),    "force push"),
]


def _check_dangerous(command: str) -> tuple[bool, str | None]:
    for pattern, reason in _DANGEROUS_PATTERNS:
        if pattern.search(command):
            return True, reason
    return False, None


class TerminalTool(ToolBase):
    """
    Execute shell commands with explicit preview and confirmation for dangerous ones.

    Every command is visible.  Dangerous commands require confirmed=True before
    execution proceeds.  Reuses run_cmd from the devenv shell helper.
    """

    @property
    def name(self) -> str:
        return "terminal"

    @property
    def description(self) -> str:
        return "Execute shell commands (dangerous commands require confirmation)"

    async def status(self) -> ToolStatus:
        return self._available()

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        # Terminal has no passive context to gather.
        return {"note": "Terminal tool is action-only; no passive context."}

    async def execute(self, req: TerminalRequest) -> TerminalResult:
        """
        Execute a shell command.

        If dangerous and confirmed=False, returns requires_confirmation=True
        without running the command.  The caller must re-submit with confirmed=True.
        """
        dangerous, reason = _check_dangerous(req.command)

        if dangerous and not req.confirmed:
            logger.info(
                "terminal command blocked pending confirmation: %r (reason: %s)",
                req.command, reason,
            )
            return TerminalResult(
                command=req.command,
                dangerous=True,
                dangerous_reason=reason,
                requires_confirmation=True,
                output=None,
                success=None,
            )

        logger.info("terminal executing: %r confirmed=%s", req.command, req.confirmed)
        ok, out = await run_cmd(
            ["bash", "-c", req.command],
            timeout=30.0,
        )
        return TerminalResult(
            command=req.command,
            dangerous=dangerous,
            dangerous_reason=reason,
            requires_confirmation=False,
            output=out,
            success=ok,
        )
