from __future__ import annotations

from core.config import settings
from providers.registry import ProviderRegistry
from providers.ollama import OllamaProvider
from providers.lmstudio import LMStudioProvider

# Populated at import time so providers are available in tests and the app alike.
provider_registry = ProviderRegistry()
provider_registry.register(OllamaProvider(settings.ollama_base_url))
provider_registry.register(LMStudioProvider(settings.lmstudio_base_url))

__all__ = ["provider_registry", "ProviderRegistry"]
