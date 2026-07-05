from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from models.ai import ToolAvailability, ToolStatus


class ToolBase(ABC):
    """
    Abstract base for all Baby tools.

    Each tool is a callable subsystem with:
    - typed availability check
    - explicit execution with auditable input/output
    - graceful degradation when the underlying service is unavailable
    """

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        ...

    @abstractmethod
    async def status(self) -> ToolStatus:
        """Lightweight availability probe — must not raise."""
        ...

    @abstractmethod
    async def gather_context(self, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """
        Collect structured data for use as AI context.

        Returns a JSON-serialisable dict.  Never raises; returns
        {"error": ...} on failure so the orchestrator can continue.
        """
        ...

    def _unavailable(self, reason: str) -> ToolStatus:
        return ToolStatus(
            name=self.name,
            description=self.description,
            availability=ToolAvailability.UNAVAILABLE,
            reason=reason,
        )

    def _available(self) -> ToolStatus:
        return ToolStatus(
            name=self.name,
            description=self.description,
            availability=ToolAvailability.AVAILABLE,
        )

    def _degraded(self, reason: str) -> ToolStatus:
        return ToolStatus(
            name=self.name,
            description=self.description,
            availability=ToolAvailability.DEGRADED,
            reason=reason,
        )
