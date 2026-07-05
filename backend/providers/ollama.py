from __future__ import annotations

import logging

import httpx

from core.errors import ProviderError
from models.ai import ModelInfo
from providers.base import AIProvider, CompletionRequest, CompletionResponse

logger = logging.getLogger("baby.providers.ollama")

_TIMEOUT = httpx.Timeout(connect=2.0, read=120.0, write=10.0, pool=5.0)


class OllamaProvider(AIProvider):
    """
    Ollama local model provider.

    Ollama REST API: https://github.com/ollama/ollama/blob/main/docs/api.md
    - GET  /api/tags              → available models
    - POST /api/chat              → chat completions (preferred)
    - POST /api/generate          → text completions (fallback)
    """

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def base_url(self) -> str:
        return self._base_url

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                return resp.status_code == 200
        except Exception as exc:
            logger.debug("ollama unavailable: %s", exc)
            return False

    async def list_models(self) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(f"{self._base_url}/api/tags")
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            raise ProviderError("ollama", f"list_models failed: {exc}") from exc

        models: list[ModelInfo] = []
        for m in data.get("models", []):
            details = m.get("details", {})
            models.append(ModelInfo(
                id=m.get("name", ""),
                name=m.get("name", ""),
                family=details.get("family"),
                size_bytes=m.get("size"),
                context_length=details.get("context_length"),
                quantization=details.get("quantization_level"),
            ))
        return models

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        messages: list[dict] = []
        if request.system:
            messages.append({"role": "system", "content": request.system})
        messages.append({"role": "user", "content": request.prompt})

        payload: dict = {
            "model": request.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": request.temperature,
                "num_predict": request.max_tokens,
            },
        }
        payload.update(request.extra)

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.post(
                    f"{self._base_url}/api/chat",
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            raise ProviderError("ollama", f"completion failed: {exc}") from exc

        msg = data.get("message", {})
        content = msg.get("content", "")
        usage = data.get("prompt_eval_count"), data.get("eval_count")
        return CompletionResponse(
            content=content,
            model=data.get("model", request.model),
            provider=self.name,
            input_tokens=usage[0],
            output_tokens=usage[1],
            raw=data,
        )
