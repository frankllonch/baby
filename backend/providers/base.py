from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class ModelInfo:
    id: str
    name: str
    family: str | None = None
    size_bytes: int | None = None
    context_length: int | None = None
    quantization: str | None = None


@dataclass
class CompletionRequest:
    model: str
    prompt: str
    system: str | None = None
    temperature: float = 0.7
    max_tokens: int = 2048
    stream: bool = False
    # Arbitrary extra params forwarded to the provider as-is.
    extra: dict[str, object] = field(default_factory=dict)


@dataclass
class CompletionResponse:
    content: str
    model: str
    provider: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    # Raw provider response for debugging; never shown in the UI by default.
    raw: dict[str, object] = field(default_factory=dict)


class AIProvider(ABC):
    """
    Abstract base for all AI model providers.

    Implementors:
      - providers/ollama.py    (local, Phase 1 stub → Phase 2 full)
      - providers/lmstudio.py  (local, Phase 1 stub → Phase 2 full)
      - providers/openai.py    (cloud, Phase 3+)
      - providers/anthropic.py (cloud, Phase 3+)

    Invariants:
      - is_available() MUST NOT raise; return False on any failure.
      - list_models() and complete() MAY raise ProviderError.
      - No provider may initiate network calls outside its own base_url.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable identifier used in logs, config, and the UI."""
        ...

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Endpoint this provider talks to."""
        ...

    @abstractmethod
    async def is_available(self) -> bool:
        """Lightweight reachability check — must complete within ~2 s."""
        ...

    @abstractmethod
    async def list_models(self) -> list[ModelInfo]:
        """Return all models accessible through this provider."""
        ...

    @abstractmethod
    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        """Generate a completion.  Raise ProviderError on failure."""
        ...
