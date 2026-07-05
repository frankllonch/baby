from __future__ import annotations

import logging

import httpx

from core.errors import ProviderError
from models.ai import ModelInfo
from providers.base import AIProvider, CompletionRequest, CompletionResponse

logger = logging.getLogger("baby.providers.lmstudio")

# LM Studio exposes an OpenAI-compatible API on port 1234 by default.
# Reference: https://lmstudio.ai/docs/local-server
_TIMEOUT = httpx.Timeout(connect=2.0, read=120.0, write=10.0, pool=5.0)


class LMStudioProvider(AIProvider):
    """
    LM Studio local model provider (OpenAI-compatible API).

    - GET  /v1/models             → available models
    - POST /v1/chat/completions   → chat completions
    """

    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    @property
    def name(self) -> str:
        return "lmstudio"

    @property
    def base_url(self) -> str:
        return self._base_url

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(f"{self._base_url}/v1/models")
                return resp.status_code == 200
        except Exception as exc:
            logger.debug("lmstudio unavailable: %s", exc)
            return False

    async def list_models(self) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.get(f"{self._base_url}/v1/models")
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            raise ProviderError("lmstudio", f"list_models failed: {exc}") from exc

        models: list[ModelInfo] = []
        for m in data.get("data", []):
            models.append(ModelInfo(
                id=m.get("id", ""),
                name=m.get("id", ""),
                family=None,
                context_length=m.get("context_length"),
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
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "stream": False,
        }
        payload.update(request.extra)

        try:
            async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
                resp = await client.post(
                    f"{self._base_url}/v1/chat/completions",
                    json=payload,
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception as exc:
            raise ProviderError("lmstudio", f"completion failed: {exc}") from exc

        choice = data.get("choices", [{}])[0]
        content = choice.get("message", {}).get("content", "")
        usage = data.get("usage", {})
        return CompletionResponse(
            content=content,
            model=data.get("model", request.model),
            provider=self.name,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
            raw=data,
        )
