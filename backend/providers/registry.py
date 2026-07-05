from __future__ import annotations

import asyncio
import logging
from providers.base import AIProvider
from models.common import ProviderStatus

logger = logging.getLogger("baby.providers.registry")


class ProviderRegistry:
    """Holds registered AI provider instances and probes their availability."""

    def __init__(self) -> None:
        self._providers: dict[str, AIProvider] = {}

    def register(self, provider: AIProvider) -> None:
        self._providers[provider.name] = provider
        logger.info("registered provider=%s url=%s", provider.name, provider.base_url)

    def get(self, name: str) -> AIProvider | None:
        return self._providers.get(name)

    def all(self) -> list[AIProvider]:
        return list(self._providers.values())

    async def probe_all(self) -> list[ProviderStatus]:
        """Concurrently probe every registered provider's availability."""
        async def _probe(p: AIProvider) -> ProviderStatus:
            try:
                ok = await asyncio.wait_for(p.is_available(), timeout=3.0)
            except Exception as exc:
                logger.debug("probe failed provider=%s err=%s", p.name, exc)
                ok = False
            return ProviderStatus(
                name=p.name,
                available=ok,
                base_url=p.base_url,
                reason=None if ok else "unreachable",
            )

        return list(await asyncio.gather(*(_probe(p) for p in self._providers.values())))
