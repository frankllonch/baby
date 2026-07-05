from __future__ import annotations

from typing import Any


class ServiceRegistry:
    """
    Lightweight service locator.

    Services register themselves at startup so the diagnostics endpoint
    can enumerate them without importing every module.  Not a full DI
    container — FastAPI's Depends() handles request-scoped injection.
    """

    def __init__(self) -> None:
        self._services: dict[str, Any] = {}

    def register(self, name: str, instance: Any) -> None:
        """Register a named service instance.  Overwrites silently on reload."""
        self._services[name] = instance

    def get(self, name: str) -> Any | None:
        return self._services.get(name)

    def names(self) -> list[str]:
        return sorted(self._services)

    def as_dict(self) -> dict[str, str]:
        """Return {name: type_name} for diagnostics serialisation."""
        return {k: type(v).__name__ for k, v in self._services.items()}


# Module-level singleton — import and use directly.
registry = ServiceRegistry()
