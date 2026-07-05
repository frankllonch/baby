from __future__ import annotations

import asyncio
import logging
from typing import Any

from models.ai import ToolAvailability, ToolStatus
from services.ai.tools.base import ToolBase

logger = logging.getLogger("baby.ai.tools.developer")


class DeveloperTool(ToolBase):
    """Docker, Git, Homebrew, Python, Node — reuses existing devenv service layer."""

    @property
    def name(self) -> str:
        return "developer"

    @property
    def description(self) -> str:
        return "Docker containers, Git repos, Homebrew packages, Python and Node toolchain"

    async def status(self) -> ToolStatus:
        return self._available()

    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        # Import here to avoid circular deps at module load time.
        from core.config import settings
        from services.devenv import (
            docker as docker_svc,
            git as git_svc,
            homebrew as brew_svc,
            node_env as node_svc,
            python_env as python_svc,
        )

        results = await asyncio.gather(
            docker_svc.get_docker_snapshot(),
            brew_svc.get_homebrew_snapshot(),
            python_svc.get_python_snapshot(),
            node_svc.get_node_snapshot(),
            git_svc.get_git_snapshot(settings.git_scan_paths),
            return_exceptions=True,
        )

        def _safe(r: object, fallback: str) -> dict:
            if isinstance(r, Exception):
                return {"error": str(r)}
            try:
                return r.model_dump()  # type: ignore[union-attr]
            except Exception:
                return {"error": fallback}

        return {
            "docker":   _safe(results[0], "docker unavailable"),
            "homebrew": _safe(results[1], "homebrew unavailable"),
            "python":   _safe(results[2], "python unavailable"),
            "node":     _safe(results[3], "node unavailable"),
            "git":      _safe(results[4], "git unavailable"),
        }
